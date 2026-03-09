from urllib.parse import parse_qs

from asgiref.sync import sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token

from .models import Message

User = get_user_model()


class ChatConsumer(AsyncJsonWebsocketConsumer):

    async def connect(self):
        self.other_user_id = int(self.scope["url_route"]["kwargs"]["other_user_id"])

        query_string = self.scope.get("query_string", b"").decode()
        params = parse_qs(query_string)
        token_key_list = params.get("token") or params.get("Token") or []
        if not token_key_list:
            await self.close()
            return

        token_key = token_key_list[0]
        try:
            token = await sync_to_async(Token.objects.select_related("user").get)(key=token_key)
        except Token.DoesNotExist:
            await self.close()
            return

        self.user = token.user
        self.scope["user"] = self.user

        ids = sorted([self.user.id, self.other_user_id])
        self.room_group_name = f"chat_{ids[0]}_{ids[1]}"

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, "room_group_name"):
            await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive_json(self, content, **kwargs):
        if not getattr(self, "user", None):
            await self.close()
            return

        msg_type = content.get("type")
        text = (content.get("content") or "").strip()
        if msg_type != "message" or not text:
            return

        other_user = await sync_to_async(User.objects.get)(pk=self.other_user_id)
        message = await sync_to_async(Message.objects.create)(
            sender=self.user,
            receiver=other_user,
            content=text,
        )

        payload = {
            "id": message.id,
            "sender": message.sender_id,
            "receiver": message.receiver_id,
            "content": message.content,
            "timestamp": message.timestamp.isoformat(),
        }

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat.message",
                "message": payload,
            },
        )

    async def chat_message(self, event):
        await self.send_json(event["message"])
