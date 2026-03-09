from django.db import models
from django.conf import settings

# 1. 课程模型 (满足 R1d)
class Course(models.Model):
    # 课程分类，用于学生端筛选
    CATEGORY_CHOICES = [
        ('CS', 'Computer Science'),
        ('BUS', 'Business'),
        ('ART', 'Art'),
        ('LNG', 'Language'),
    ]

    category = models.CharField(max_length=3, choices=CATEGORY_CHOICES, default='CS')
    title = models.CharField(max_length=255)
    description = models.TextField()
    # 关联老师：只有身份为老师的用户才能创建
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='created_courses'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class Enrollment(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('ACCEPTED', 'Accepted'),
        ('REJECTED', 'Rejected'),
    ]
    PROGRESS_CHOICES = [
        ('TAKING', 'Taking'),
        ('PASSED', 'Passed'),
        ('BLOCKED', 'Blocked'),
    ]
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='enrolled_courses'
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='enrollments'
    )
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    # 课程进度：仅对 ACCEPTED 的选课生效，用于显示 taking / passed / blocked
    progress = models.CharField(max_length=10, choices=PROGRESS_CHOICES, default='TAKING')
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'course')

    def __str__(self):
        return f"{self.student} -> {self.course} ({self.status})"

# 3. 课程材料模型 (满足 R1j)：topic(title)、description、任意类型文件
class CourseMaterial(models.Model):
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='materials'
    )
    title = models.CharField(max_length=255)  # topic
    description = models.TextField(blank=True)
    file = models.FileField(upload_to='course_materials/')
    uploaded_at = models.DateTimeField(auto_now_add=True)