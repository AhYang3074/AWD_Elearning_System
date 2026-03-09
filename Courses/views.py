from rest_framework import generics, permissions, status
from django.shortcuts import get_object_or_404
from rest_framework.authentication import TokenAuthentication
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Count, Q
from .models import Course, Enrollment, CourseMaterial
from .serializers import CourseSerializer, EnrollmentSerializer, CourseMaterialSerializer
from Accounts.notifications_helper import notify_enrollment_accepted, notify_new_material, notify_new_applicant


class IsTeacherUser(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_teacher)


class IsStudentUser(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_student)


class CourseCreateAPIView(generics.CreateAPIView):
    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    # 使用 Token 认证，并严格限制为老师
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsTeacherUser]

    def perform_create(self, serializer):
        # 自动将当前登录用户绑定为课程老师
        serializer.save(teacher=self.request.user)


class CourseListAPIView(generics.ListAPIView):

    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    authentication_classes = [TokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset().select_related('teacher')
        category = self.request.query_params.get('category')
        if category:
            qs = qs.filter(category=category)
        search = (self.request.query_params.get('search') or '').strip()
        if search:
            qs = qs.filter(
                Q(title__icontains=search) |
                Q(teacher__real_name__icontains=search) |
                Q(teacher__username__icontains=search)
            )
        return qs


class MyCoursesAPIView(generics.ListAPIView):

    serializer_class = CourseSerializer
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsTeacherUser]

    def get_queryset(self):
        qs = Course.objects.filter(teacher=self.request.user).annotate(
            pending_applicants_count=Count('enrollments', filter=Q(enrollments__status='PENDING'))
        )
        search = (self.request.query_params.get('search') or '').strip()
        if search:
            qs = qs.filter(Q(title__icontains=search) | Q(teacher__real_name__icontains=search) | Q(teacher__username__icontains=search))
        return qs


# ----- Student: Apply for course -----
class ApplyCourseAPIView(APIView):
    """POST: student applies to a course (creates Enrollment with status=PENDING)."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsStudentUser]

    def post(self, request, course_id):
        course = get_object_or_404(Course, pk=course_id)
        enrollment, created = Enrollment.objects.get_or_create(
            student=request.user,
            course=course,
            defaults={'status': 'PENDING'},
        )
        should_notify = created
        if not created:
            if enrollment.status == 'PENDING':
                return Response({'error': 'You have already applied to this course.'}, status=status.HTTP_400_BAD_REQUEST)
            if enrollment.status == 'ACCEPTED':
                return Response({'error': 'You are already enrolled in this course.'}, status=status.HTTP_400_BAD_REQUEST)
            # REJECTED: allow re-apply by updating to PENDING
            enrollment.status = 'PENDING'
            enrollment.save(update_fields=['status'])
            should_notify = True
        if should_notify:
            teacher = course.teacher
            student_name = request.user.real_name or request.user.username
            notify_new_applicant(teacher, course.title, student_name)
        return Response({'message': 'Application submitted successfully.'}, status=status.HTTP_201_CREATED)


# ----- Teacher: Course detail, edit, delete -----
class CourseDetailAPIView(APIView):
    """GET one course; PATCH update (teacher owner); DELETE (teacher owner)."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def get_course(self, pk):
        return get_object_or_404(Course, pk=pk)

    def get(self, request, pk):
        course = self.get_course(pk)
        serializer = CourseSerializer(course)
        return Response(serializer.data)

    def patch(self, request, pk):
        if not request.user.is_teacher:
            return Response({'error': 'Only the course teacher can edit.'}, status=status.HTTP_403_FORBIDDEN)
        course = self.get_course(pk)
        if course.teacher_id != request.user.id:
            return Response({'error': 'Only the course teacher can edit.'}, status=status.HTTP_403_FORBIDDEN)
        serializer = CourseSerializer(course, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        if not request.user.is_teacher:
            return Response({'error': 'Only the course teacher can delete.'}, status=status.HTTP_403_FORBIDDEN)
        course = self.get_course(pk)
        if course.teacher_id != request.user.id:
            return Response({'error': 'Only the course teacher can delete.'}, status=status.HTTP_403_FORBIDDEN)
        course.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ----- Teacher: List applicants (PENDING only); accept/reject -----
class CourseApplicantsAPIView(APIView):
    """GET: list PENDING applicants only. Accepted students do not appear here."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsTeacherUser]

    def get(self, request, course_id):
        course = get_object_or_404(Course, pk=course_id)
        if course.teacher_id != request.user.id:
            return Response({'error': 'You can only view applicants for your own courses.'}, status=status.HTTP_403_FORBIDDEN)
        enrollments = Enrollment.objects.filter(course=course, status='PENDING').order_by('-enrolled_at')
        serializer = EnrollmentSerializer(enrollments, many=True)
        return Response(serializer.data)


# ----- Teacher: List students (ACCEPTED only) -----
class CourseStudentsAPIView(APIView):
    """GET: list enrolled students (status=ACCEPTED) for this course."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsTeacherUser]

    def get(self, request, course_id):
        course = get_object_or_404(Course, pk=course_id)
        if course.teacher_id != request.user.id:
            return Response({'error': 'Forbidden.'}, status=status.HTTP_403_FORBIDDEN)
        enrollments = Enrollment.objects.filter(course=course, status='ACCEPTED').order_by('-enrolled_at')
        serializer = EnrollmentSerializer(enrollments, many=True)
        return Response(serializer.data)


class EnrollmentRespondAPIView(APIView):
    """POST: teacher accept or reject an application. Body: { "action": "accept" | "reject" }"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsTeacherUser]

    def post(self, request, enrollment_id):
        enrollment = get_object_or_404(Enrollment, pk=enrollment_id)
        if enrollment.course.teacher_id != request.user.id:
            return Response({'error': 'You can only respond to applications for your own courses.'}, status=status.HTTP_403_FORBIDDEN)
        action = (request.data.get('action') or '').strip().lower()
        if action not in ('accept', 'reject'):
            return Response({'error': 'action must be "accept" or "reject".'}, status=status.HTTP_400_BAD_REQUEST)
        enrollment.status = 'ACCEPTED' if action == 'accept' else 'REJECTED'
        enrollment.save(update_fields=['status'])
        if action == 'accept':
            notify_enrollment_accepted(enrollment.student, enrollment.course.title)
        return Response({'message': f'Application {action}ed.', 'status': enrollment.status})


class EnrollmentBlockToggleAPIView(APIView):
    """POST: teacher block/unblock/pass an enrolled student. Body: { "action": "block" | "unblock" | "pass" }"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsTeacherUser]

    def post(self, request, enrollment_id):
        enrollment = get_object_or_404(Enrollment, pk=enrollment_id)
        if enrollment.course.teacher_id != request.user.id:
            return Response({'error': 'You can only manage students for your own courses.'}, status=status.HTTP_403_FORBIDDEN)
        if enrollment.status != 'ACCEPTED':
            return Response({'error': 'Only accepted students can be managed.'}, status=status.HTTP_400_BAD_REQUEST)
        action = (request.data.get('action') or '').strip().lower()
        if action not in ('block', 'unblock', 'pass'):
            return Response({'error': 'action must be "block", "unblock", or "pass".'}, status=status.HTTP_400_BAD_REQUEST)
        if action == 'pass':
            enrollment.progress = 'PASSED'
        elif action == 'block':
            enrollment.progress = 'BLOCKED'
        else:
            enrollment.progress = 'TAKING'
        enrollment.save(update_fields=['progress'])
        return Response({'message': f'Student {action}ed.', 'progress': enrollment.progress})


# ----- Student: which courses have I applied to (for browse page) -----
class MyApplicationsAPIView(APIView):
    """GET: list of { course_id, status } for current student's applications."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsStudentUser]

    def get(self, request):
        enrollments = Enrollment.objects.filter(student=request.user).values('course_id', 'status')
        return Response([{'course_id': e['course_id'], 'status': e['status']} for e in enrollments])


# ----- Teacher: total pending applicants across all courses -----
class PendingApplicantsCountAPIView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsTeacherUser]

    def get(self, request):
        total = Enrollment.objects.filter(course__teacher=request.user, status='PENDING').count()
        return Response({'count': total})


# ----- Student: My enrolments (accepted only) -----
class MyEnrolledAPIView(APIView):
    """GET: list courses the student is enrolled in (status=ACCEPTED)."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsStudentUser]

    def get(self, request):
        enrollments = Enrollment.objects.filter(student=request.user, status='ACCEPTED').select_related('course', 'course__teacher')
        search = (request.query_params.get('search') or '').strip()
        if search:
            enrollments = enrollments.filter(
                Q(course__title__icontains=search) |
                Q(course__teacher__real_name__icontains=search) |
                Q(course__teacher__username__icontains=search)
            )
        out = []
        for en in enrollments:
            out.append({
                'id': en.id,
                'enrolled_at': en.enrolled_at,
                'progress': en.progress,
                'course': CourseSerializer(en.course).data,
            })
        return Response(out)


# ----- Materials: list for course (teacher owner OR enrolled student) -----
class CourseMaterialsListAPIView(APIView):
    """GET: list materials. Allowed for course teacher or student with ACCEPTED enrollment."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, course_id):
        course = get_object_or_404(Course, pk=course_id)
        is_teacher = course.teacher_id == request.user.id
        is_enrolled = Enrollment.objects.filter(course=course, student=request.user, status='ACCEPTED').exists()
        if not is_teacher and not is_enrolled:
            return Response({'error': 'Forbidden.'}, status=status.HTTP_403_FORBIDDEN)
        materials = CourseMaterial.objects.filter(course=course).order_by('-uploaded_at')
        serializer = CourseMaterialSerializer(materials, many=True)
        data = serializer.data
        for i, mat in enumerate(materials):
            if mat.file:
                data[i]['file_url'] = request.build_absolute_uri(mat.file.url)
        return Response(data)


class CourseMaterialUploadAPIView(APIView):
    """POST: upload a material (topic/title + description + file). Teacher only. Accepts any file type."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsTeacherUser]

    def post(self, request, course_id):
        course = get_object_or_404(Course, pk=course_id)
        if course.teacher_id != request.user.id:
            return Response({'error': 'Forbidden.'}, status=status.HTTP_403_FORBIDDEN)
        title = (request.data.get('title') or request.data.get('topic') or '').strip()
        if not title and request.FILES.get('file'):
            title = request.FILES['file'].name
        if not title:
            return Response({'error': 'Topic (title) or file name is required.'}, status=status.HTTP_400_BAD_REQUEST)
        file_obj = request.FILES.get('file')
        if not file_obj:
            return Response({'error': 'File is required.'}, status=status.HTTP_400_BAD_REQUEST)
        description = (request.data.get('description') or '').strip()
        mat = CourseMaterial.objects.create(course=course, title=title, description=description, file=file_obj)
        students = [e.student for e in Enrollment.objects.filter(course=course, status='ACCEPTED').select_related('student')]
        if students:
            notify_new_material(students, course.title, title)
        serializer = CourseMaterialSerializer(mat)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CourseMaterialDetailAPIView(APIView):
    """GET one material; PATCH update (title, description, optional new file); DELETE. Teacher only, own course."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsTeacherUser]

    def get_material(self, course_id, material_id):
        course = get_object_or_404(Course, pk=course_id)
        if course.teacher_id != self.request.user.id:
            return None, course
        mat = get_object_or_404(CourseMaterial, pk=material_id, course=course)
        return mat, course

    def get(self, request, course_id, material_id):
        mat, _ = self.get_material(course_id, material_id)
        if mat is None:
            return Response({'error': 'Forbidden.'}, status=status.HTTP_403_FORBIDDEN)
        serializer = CourseMaterialSerializer(mat)
        data = serializer.data
        if mat.file:
            data['file_url'] = request.build_absolute_uri(mat.file.url)
        return Response(data)

    def patch(self, request, course_id, material_id):
        mat, _ = self.get_material(course_id, material_id)
        if mat is None:
            return Response({'error': 'Forbidden.'}, status=status.HTTP_403_FORBIDDEN)
        title = (request.data.get('title') or request.data.get('topic') or '').strip()
        if title:
            mat.title = title
        if 'description' in request.data:
            mat.description = (request.data.get('description') or '').strip()
        if request.FILES.get('file'):
            mat.file = request.FILES['file']
        mat.save()
        serializer = CourseMaterialSerializer(mat)
        return Response(serializer.data)

    def delete(self, request, course_id, material_id):
        mat, _ = self.get_material(course_id, material_id)
        if mat is None:
            return Response({'error': 'Forbidden.'}, status=status.HTTP_403_FORBIDDEN)
        mat.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)