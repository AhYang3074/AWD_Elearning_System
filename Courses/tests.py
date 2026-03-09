from django.test import TestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient
from rest_framework import status
from rest_framework.authtoken.models import Token
from Accounts.models import User, Notification
from .models import Course, Enrollment, CourseMaterial


class CoursesTestCase(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.teacher = User.objects.create_user(
            username='TEACHER', password='pass1234', email='t@gmail.com',
            is_teacher=True, real_name='Prof Wang',
        )
        self.student = User.objects.create_user(
            username='STUDENT', password='pass1234', email='s@gmail.com',
            is_student=True, real_name='Li Ming',
        )
        self.teacher_token = Token.objects.create(user=self.teacher)
        self.student_token = Token.objects.create(user=self.student)
        self.course = Course.objects.create(
            title='Intro to Python', description='Basics of Python',
            category='CS', teacher=self.teacher,
        )


class CourseCreateTests(CoursesTestCase):

    def test_teacher_creates_course(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.teacher_token.key)
        res = self.client.post('/courses/api/create/', {
            'title': 'Advanced Django',
            'description': 'Deep dive into Django',
            'category': 'CS',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['teacher'], self.teacher.id)

    def test_student_cannot_create_course(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.student_token.key)
        res = self.client.post('/courses/api/create/', {
            'title': 'Should Fail',
            'description': 'Not allowed',
            'category': 'CS',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class EnrollmentFlowTests(CoursesTestCase):

    def test_student_applies_to_course(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.student_token.key)
        res = self.client.post(f'/courses/api/apply/{self.course.id}/')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        enrollment = Enrollment.objects.get(student=self.student, course=self.course)
        self.assertEqual(enrollment.status, 'PENDING')
        self.assertTrue(
            Notification.objects.filter(user=self.teacher, ntype='NEW_APPLICANT').exists()
        )

    def test_teacher_accepts_application(self):
        enrollment = Enrollment.objects.create(
            student=self.student, course=self.course, status='PENDING',
        )
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.teacher_token.key)
        res = self.client.post(
            f'/courses/api/enrollments/{enrollment.id}/respond/',
            {'action': 'accept'}, format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, 'ACCEPTED')
        self.assertTrue(
            Notification.objects.filter(user=self.student, ntype='ENROLLMENT_ACCEPTED').exists()
        )

    def test_duplicate_application_rejected(self):
        Enrollment.objects.create(
            student=self.student, course=self.course, status='PENDING',
        )
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.student_token.key)
        res = self.client.post(f'/courses/api/apply/{self.course.id}/')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)


class CourseListAndFilterTests(CoursesTestCase):

    def test_list_courses_with_search(self):
        Course.objects.create(
            title='Art History', description='Art stuff',
            category='ART', teacher=self.teacher,
        )
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.teacher_token.key)
        res = self.client.get('/courses/api/list/', {'search': 'Python'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        titles = [c['title'] for c in res.data]
        self.assertIn('Intro to Python', titles)
        self.assertNotIn('Art History', titles)

    def test_course_materials_access_control(self):
        mat = CourseMaterial.objects.create(
            course=self.course, title='Lesson 1',
            file=SimpleUploadedFile('notes.txt', b'content'),
        )
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.student_token.key)
        res = self.client.get(f'/courses/api/courses/{self.course.id}/materials/')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

        Enrollment.objects.create(
            student=self.student, course=self.course, status='ACCEPTED',
        )
        res = self.client.get(f'/courses/api/courses/{self.course.id}/materials/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)
