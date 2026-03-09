from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    is_student = models.BooleanField(default=False)
    is_teacher = models.BooleanField(default=False)
    
    real_name = models.CharField(max_length=100, blank=True)
    profile_photo = models.ImageField(upload_to='profile_photos/', null=True, blank=True)
    
    def save(self, *args, **kwargs):
        if self.username:
            self.username = self.username.upper()
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.username} ({'Teacher' if self.is_teacher else 'Student'})"


class Post(models.Model):
    MEDIA_CHOICES = [
        ('image', 'Image'),
        ('video', 'Video'),
    ]
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posts')
    content = models.TextField(blank=True)
    media = models.FileField(upload_to='post_media/%Y/%m/', null=True, blank=True)
    media_type = models.CharField(max_length=10, choices=MEDIA_CHOICES, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Post by {self.author} at {self.created_at}"


class PostLike(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='post_likes')
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='likes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'post')

    def __str__(self):
        return f"{self.user} likes {self.post}"


class PostComment(models.Model):
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='post_comments')
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.author}: {self.content[:30]}..."


class Notification(models.Model):
    TYPE_CHOICES = [
        ('ENROLLMENT_ACCEPTED', 'Enrollment accepted'),
        ('NEW_MATERIAL', 'New material'),
        ('NEW_APPLICANT', 'New applicant'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    ntype = models.CharField(max_length=20, choices=TYPE_CHOICES)
    title = models.CharField(max_length=200)
    message = models.TextField(blank=True)
    link = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user}: {self.ntype} - {self.title}"