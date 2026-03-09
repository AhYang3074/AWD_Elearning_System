"""Helper to create notifications. Call from Courses app when events occur."""
from .models import Notification


def notify_enrollment_accepted(student, course_title):
    """Notify student that their enrollment was accepted."""
    Notification.objects.create(
        user=student,
        ntype='ENROLLMENT_ACCEPTED',
        title='Enrollment accepted',
        message=f'Your application for "{course_title}" has been accepted.',
        link='/courses/enrolled/',
    )


def notify_new_material(students, course_title, material_title):
    """Notify enrolled students that teacher uploaded new material."""
    for student in students:
        Notification.objects.create(
            user=student,
            ntype='NEW_MATERIAL',
            title='New course material',
            message=f'New material "{material_title}" in "{course_title}".',
            link='/courses/enrolled/',
        )


def notify_new_applicant(teacher, course_title, student_name):
    """Notify teacher that a student applied to their course."""
    Notification.objects.create(
        user=teacher,
        ntype='NEW_APPLICANT',
        title='New applicant',
        message=f'{student_name} applied to "{course_title}".',
        link='/courses/my/',
    )
