from rest_framework import serializers
from .models import Course, CourseMaterial, Enrollment


class CourseSerializer(serializers.ModelSerializer):
    teacher_name = serializers.ReadOnlyField(source='teacher.real_name')
    pending_applicants_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Course
        fields = ['id', 'title', 'description', 'category', 'teacher', 'teacher_name', 'created_at', 'pending_applicants_count']
        read_only_fields = ['teacher']


class EnrollmentSerializer(serializers.ModelSerializer):
    student_name = serializers.ReadOnlyField(source='student.real_name')
    student_username = serializers.ReadOnlyField(source='student.username')

    class Meta:
        model = Enrollment
        fields = ['id', 'student', 'student_name', 'student_username', 'course', 'status', 'progress', 'enrolled_at']
        read_only_fields = ['student', 'course', 'status', 'progress', 'enrolled_at']


class CourseMaterialSerializer(serializers.ModelSerializer):
    class Meta:
        model = CourseMaterial
        fields = ['id', 'course', 'title', 'description', 'file', 'uploaded_at']
        read_only_fields = ['course', 'uploaded_at'] 