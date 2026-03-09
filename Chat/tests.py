from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from rest_framework.authtoken.models import Token
from Accounts.models import User
from .models import Message


class ChatTestCase(TestCase):
    """Shared setup: two users with tokens and a few pre-existing messages."""

    def setUp(self):
        self.client = APIClient()
        self.user_a = User.objects.create_user(
            username='USERA', password='pass1234', email='a@gmail.com',
            is_student=True, real_name='User A',
        )
        self.user_b = User.objects.create_user(
            username='USERB', password='pass1234', email='b@gmail.com',
            is_teacher=True, real_name='User B',
        )
        self.token_a = Token.objects.create(user=self.user_a)
        self.token_b = Token.objects.create(user=self.user_b)


class SendMessageTests(ChatTestCase):

    def test_send_message_via_api(self):
        """POST to /chat/api/history/ creates a message and returns it."""
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token_a.key)
        res = self.client.post('/chat/api/history/', {
            'receiver': self.user_b.id,
            'content': 'Hello!',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['sender'], self.user_a.id)
        self.assertEqual(res.data['content'], 'Hello!')
        self.assertEqual(Message.objects.count(), 1)

    def test_send_message_unauthenticated(self):
        """Unauthenticated request is rejected."""
        res = self.client.post('/chat/api/history/', {
            'receiver': self.user_b.id,
            'content': 'Nope',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class ChatHistoryTests(ChatTestCase):

    def test_get_chat_history(self):
        """GET returns messages between the two users in chronological order."""
        Message.objects.create(sender=self.user_a, receiver=self.user_b, content='Hi')
        Message.objects.create(sender=self.user_b, receiver=self.user_a, content='Hey')
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token_a.key)
        res = self.client.get(f'/chat/api/history/?with_user={self.user_b.id}')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 2)
        self.assertEqual(res.data[0]['content'], 'Hi')
        self.assertEqual(res.data[1]['content'], 'Hey')

    def test_messages_marked_read_on_get(self):
        """Fetching history marks incoming messages as read."""
        msg = Message.objects.create(
            sender=self.user_b, receiver=self.user_a, content='Read me',
        )
        self.assertFalse(msg.is_read)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token_a.key)
        self.client.get(f'/chat/api/history/?with_user={self.user_b.id}')
        msg.refresh_from_db()
        self.assertTrue(msg.is_read)


class ChatContactsTests(ChatTestCase):

    def test_contacts_include_unread_count(self):
        """Contacts endpoint reports correct unread count per user."""
        Message.objects.create(sender=self.user_b, receiver=self.user_a, content='m1')
        Message.objects.create(sender=self.user_b, receiver=self.user_a, content='m2')
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token_a.key)
        res = self.client.get('/chat/api/contacts/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        all_contacts = res.data.get('students', []) + res.data.get('teachers', [])
        b_contact = next(c for c in all_contacts if c['id'] == self.user_b.id)
        self.assertEqual(b_contact['unread_count'], 2)

    def test_unread_count_endpoint(self):
        """Global unread count returns total unread messages for the user."""
        Message.objects.create(sender=self.user_b, receiver=self.user_a, content='x')
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token_a.key)
        res = self.client.get('/chat/api/unread-count/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 1)
