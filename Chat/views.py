from rest_framework import generics, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.authentication import TokenAuthentication
from .models import Message
from .serializers import MessageSerializer
from django.db.models import Q
from django.shortcuts import render
from django.contrib.auth import get_user_model

User = get_user_model()


def chat_page(request):
    return render(request, 'Chat/chat.html')


# 联系人列表：除自己外的所有用户，按 Students / Teachers 分组，并附带未读数与最近消息时间
class ChatContactsView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        me = request.user
        students = User.objects.filter(is_student=True).exclude(id=me.id).order_by('real_name', 'username')
        teachers = User.objects.filter(is_teacher=True).exclude(id=me.id).order_by('real_name', 'username')

        def with_meta(users):
            data = []
            for u in users:
                unread = Message.objects.filter(receiver=me, sender=u, is_read=False).count()
                last_msg = Message.objects.filter(
                    (Q(sender=me, receiver=u) | Q(sender=u, receiver=me))
                ).order_by('-timestamp').first()
                last_ts = last_msg.timestamp.isoformat() if last_msg else None
                data.append({
                    'id': u.id,
                    'real_name': u.real_name or u.username,
                    'username': u.username,
                    'unread_count': unread,
                    'last_message_at': last_ts,
                })
            return data

        return Response({
            'students': with_meta(students),
            'teachers': with_meta(teachers),
        })


# 未读消息数
class ChatUnreadCountView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        count = Message.objects.filter(receiver=request.user, is_read=False).count()
        return Response({'count': count})


# 聊天历史 + 发送消息
class ChatHistoryView(generics.ListCreateAPIView):
    serializer_class = MessageSerializer
    authentication_classes = [TokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        other_user_id = self.request.query_params.get('with_user')
        if not other_user_id:
            return Message.objects.none()
        user = self.request.user
        return Message.objects.filter(
            (Q(sender=user) & Q(receiver_id=other_user_id)) |
            (Q(sender_id=other_user_id) & Q(receiver=user))
        ).order_by('timestamp')

    def get(self, request, *args, **kwargs):
        other_user_id = request.query_params.get('with_user')
        resp = super().get(request, *args, **kwargs)
        if other_user_id and resp.status_code == 200:
            Message.objects.filter(receiver=request.user, sender_id=other_user_id, is_read=False).update(is_read=True)
        return resp

    def perform_create(self, serializer):
        serializer.save(sender=self.request.user)