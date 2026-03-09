from django.urls import path
from django.shortcuts import render
from .views import (
    CourseCreateAPIView,
    CourseListAPIView,
    MyCoursesAPIView,
    ApplyCourseAPIView,
    CourseDetailAPIView,
    CourseApplicantsAPIView,
    CourseStudentsAPIView,
    EnrollmentRespondAPIView,
    EnrollmentBlockToggleAPIView,
    MyApplicationsAPIView,
    PendingApplicantsCountAPIView,
    MyEnrolledAPIView,
    CourseMaterialsListAPIView,
    CourseMaterialUploadAPIView,
    CourseMaterialDetailAPIView,
)


def create_course_page(request):
    return render(request, 'Courses/create_course.html')


def my_courses_page(request):
    return render(request, 'Courses/myCourses.html')


def enrolled_page(request):
    return render(request, 'Courses/enrolled.html')


def edit_course_page(request, course_id):
    return render(request, 'Courses/edit_course.html', {'course_id': course_id})


def upload_materials_page(request):
    return render(request, 'Courses/upload_materials.html')


urlpatterns = [
    path('create/', create_course_page, name='create_course_page'),
    path('api/create/', CourseCreateAPIView.as_view(), name='create_course_api'),

    path('my/', my_courses_page, name='my_courses_page'),
    path('list/', my_courses_page, name='browse_courses_page'),
    path('enrolled/', enrolled_page, name='enrolled_page'),

    path('api/list/', CourseListAPIView.as_view(), name='courses_list_api'),
    path('api/my/', MyCoursesAPIView.as_view(), name='my_courses_api'),
    path('api/apply/<int:course_id>/', ApplyCourseAPIView.as_view(), name='apply_course_api'),
    path('api/courses/<int:pk>/', CourseDetailAPIView.as_view(), name='course_detail_api'),
    path('api/courses/<int:course_id>/applicants/', CourseApplicantsAPIView.as_view(), name='course_applicants_api'),
    path('api/courses/<int:course_id>/students/', CourseStudentsAPIView.as_view(), name='course_students_api'),
    path('api/enrollments/<int:enrollment_id>/respond/', EnrollmentRespondAPIView.as_view(), name='enrollment_respond_api'),
    path('api/pending-applicants-count/', PendingApplicantsCountAPIView.as_view(), name='pending_applicants_count_api'),
    path('api/enrollments/<int:enrollment_id>/block-toggle/', EnrollmentBlockToggleAPIView.as_view(), name='enrollment_block_toggle_api'),
    path('api/my-applications/', MyApplicationsAPIView.as_view(), name='my_applications_api'),
    path('api/enrolled/', MyEnrolledAPIView.as_view(), name='my_enrolled_api'),

    path('<int:course_id>/edit/', edit_course_page, name='edit_course_page'),
    path('materials/upload/', upload_materials_page, name='upload_materials_page'),
    path('api/courses/<int:course_id>/materials/', CourseMaterialsListAPIView.as_view(), name='course_materials_list_api'),
    path('api/courses/<int:course_id>/materials/upload/', CourseMaterialUploadAPIView.as_view(), name='course_material_upload_api'),
    path('api/courses/<int:course_id>/materials/<int:material_id>/', CourseMaterialDetailAPIView.as_view(), name='course_material_detail_api'),
]