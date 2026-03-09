from django.urls import path
from .views import (
    RegisterView, register_page, login_page, LoginAPIView,
    dashboard_page, profile_page, ProfileAPIView, ChangePasswordAPIView,
    PostListCreateAPIView, PostLikeToggleAPIView, PostCommentsAPIView,
    MyPostsAPIView, PostDetailAPIView, NotificationListAPIView,
)

urlpatterns = [
    # Register
    path('register/', register_page, name='register_page'),
    path('api/register/', RegisterView.as_view(), name='register_api'),

    # Login
    path('login/', login_page, name='login_page'),
    path('api/login/', LoginAPIView.as_view(), name='login_api'),

    # Dashboard
    path('dashboard/', dashboard_page, name='dashboard'),

    # Profile
    path('profile/', profile_page, name='profile_page'),
    path('api/profile/', ProfileAPIView.as_view(), name='profile_api'),
    path('api/profile/change-password/', ChangePasswordAPIView.as_view(), name='change_password_api'),
    path('api/notifications/', NotificationListAPIView.as_view(), name='notifications_api'),

    # Feed / Posts (Home)
    path('api/posts/', PostListCreateAPIView.as_view(), name='posts_list_create'),
    path('api/posts/mine/', MyPostsAPIView.as_view(), name='my_posts'),
    path('api/posts/<int:post_id>/', PostDetailAPIView.as_view(), name='post_detail'),
    path('api/posts/<int:post_id>/like/', PostLikeToggleAPIView.as_view(), name='post_like_toggle'),
    path('api/posts/<int:post_id>/comments/', PostCommentsAPIView.as_view(), name='post_comments'),
]