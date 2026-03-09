from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from rest_framework.authtoken.models import Token
from .models import User, Post, PostLike, PostComment, Notification


class AccountsTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.student = User.objects.create_user(
            username='STUDENT1', password='pass1234', email='stu@gmail.com',
            is_student=True, real_name='Alice',
        )
        self.teacher = User.objects.create_user(
            username='TEACHER1', password='pass1234', email='tea@gmail.com',
            is_teacher=True, real_name='Bob',
        )
        self.student_token = Token.objects.create(user=self.student)
        self.teacher_token = Token.objects.create(user=self.teacher)


class RegisterTests(AccountsTestCase):

    def test_register_valid_user(self):
        data = {
            'username': 'newuser',
            'password': 'securepass1',
            'email': 'new@gmail.com',
            'real_name': 'New User',
            'is_student': True,
        }
        res = self.client.post('/accounts/api/register/', data, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(username='NEWUSER').exists())

    def test_register_invalid_email_domain(self):
        data = {
            'username': 'bademail',
            'password': 'securepass1',
            'email': 'test@yahoo.com',
            'is_student': True,
        }
        res = self.client.post('/accounts/api/register/', data, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', res.data)

    def test_register_short_password(self):
        data = {
            'username': 'shortpw',
            'password': 'abc',
            'email': 'sp@gmail.com',
            'is_student': True,
        }
        res = self.client.post('/accounts/api/register/', data, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_cannot_be_both_student_and_teacher(self):
        data = {
            'username': 'dual',
            'password': 'securepass1',
            'email': 'dual@gmail.com',
            'is_student': True,
            'is_teacher': True,
        }
        res = self.client.post('/accounts/api/register/', data, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(User.objects.filter(username='DUAL').exists())


class LoginTests(AccountsTestCase):

    def test_login_success(self):
        res = self.client.post('/accounts/api/login/', {
            'username': 'student1',
            'password': 'pass1234',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn('token', res.data)
        self.assertTrue(res.data['is_student'])

    def test_login_invalid_credentials(self):
        res = self.client.post('/accounts/api/login/', {
            'username': 'student1',
            'password': 'wrongpassword',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class ProfileAndPasswordTests(AccountsTestCase):

    def test_get_profile(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.student_token.key)
        res = self.client.get('/accounts/api/profile/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['username'], 'STUDENT1')
        self.assertEqual(res.data['real_name'], 'Alice')

    def test_change_password(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.student_token.key)
        res = self.client.post('/accounts/api/profile/change-password/', {
            'old_password': 'pass1234',
            'new_password': 'newpass12',
            'new_password_confirm': 'newpass12',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.student.refresh_from_db()
        self.assertTrue(self.student.check_password('newpass12'))
