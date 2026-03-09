from django.shortcuts import render
from rest_framework import status, generics
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.authentication import TokenAuthentication
from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from .models import Post, PostLike, PostComment, Notification
from .serializers import UserSerializer, ProfileSerializer, PostSerializer, PostCommentSerializer
from .validators import validate_password_length
from rest_framework.exceptions import ValidationError as DRFValidationError

# --- Register ---
# --- 1. 新增：负责渲染 HTML 页面的 View ---
def register_page(request):
    """
    这个视图专门用于在浏览器中显示你写的 HTML 注册页面
    """
    return render(request, 'Accounts/register.html')

# --- 2. 现有的 API View (保持不变或微调) ---
class RegisterView(generics.CreateAPIView):
    permission_classes = [AllowAny]
    serializer_class = UserSerializer

    def post(self, request, *args, **kwargs):
        # 注意：因为你要上传图片，所以数据会从 request.data 中获取
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "User registered successfully!",
                "user": serializer.data
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# --- Login ---
# 1. 负责渲染登录页面的 View
def login_page(request):
    return render(request, 'Accounts/login.html')

# 2. 负责处理登录逻辑的 API
class LoginAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        # Normalise username to uppercase so login is case-insensitive
        raw_username = request.data.get('username') or ''
        username = raw_username.upper()
        password = request.data.get('password')
        
        # 验证用户名和密码
        user = authenticate(username=username, password=password)
        
        if user:
            # 获取或创建 Token (令牌)
            token, created = Token.objects.get_or_create(user=user)
            return Response({
                "token": token.key,
                "user_id": user.id,
                "is_teacher": user.is_teacher,
                "is_student": user.is_student,
                "real_name": user.real_name,
                "message": "Login successful!"
            }, status=status.HTTP_200_OK)
        else:
            return Response({"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)


# --- Dashboard ---
def dashboard_page(request):
    return render(request, 'Accounts/dashboard.html')


# --- Profile ---
def profile_page(request):
    return render(request, 'Accounts/profile.html')


class ProfileAPIView(APIView):
    """GET current user profile; PATCH to update real_name, username, profile_photo."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = ProfileSerializer(request.user)
        data = serializer.data
        if request.user.profile_photo:
            data['profile_photo_url'] = request.build_absolute_uri(request.user.profile_photo.url)
        else:
            data['profile_photo_url'] = None
        return Response(data)

    def patch(self, request):
        serializer = ProfileSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            data = serializer.data
            if request.user.profile_photo:
                data['profile_photo_url'] = request.build_absolute_uri(request.user.profile_photo.url)
            else:
                data['profile_photo_url'] = None
            return Response(data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ChangePasswordAPIView(APIView):
    """POST: old_password, new_password, new_password_confirm. Validates old then sets new."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        old_password = request.data.get('old_password')
        new_password = request.data.get('new_password')
        new_password_confirm = request.data.get('new_password_confirm')

        if not old_password:
            return Response({'error': 'Current password is required.'}, status=status.HTTP_400_BAD_REQUEST)
        if not request.user.check_password(old_password):
            return Response({'error': 'Current password is incorrect.'}, status=status.HTTP_400_BAD_REQUEST)
        if not new_password or not new_password_confirm:
            return Response({'error': 'New password and confirmation are required.'}, status=status.HTTP_400_BAD_REQUEST)
        if new_password != new_password_confirm:
            return Response({'error': 'New passwords do not match.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            validate_password_length(new_password)
        except DRFValidationError as e:
            msg = e.detail[0] if isinstance(e.detail, list) else str(e.detail)
            return Response({'error': msg}, status=status.HTTP_400_BAD_REQUEST)

        request.user.set_password(new_password)
        request.user.save()
        return Response({'message': 'Password changed successfully.'}, status=status.HTTP_200_OK)


# --- Feed / Posts (Home page social feed) ---
def _infer_media_type(content_type):
    """Infer image or video from content type."""
    if not content_type:
        return None
    ct = content_type.lower()
    if 'image' in ct:
        return 'image'
    if 'video' in ct:
        return 'video'
    return None


class NotificationListAPIView(APIView):
    """GET: list notifications for current user. PATCH: mark as read."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        notifications = Notification.objects.filter(user=request.user).order_by('-created_at')[:50]
        data = [{
            'id': n.id,
            'ntype': n.ntype,
            'title': n.title,
            'message': n.message,
            'link': n.link,
            'created_at': n.created_at.isoformat(),
            'read': n.read,
        } for n in notifications]
        return Response(data)

    def patch(self, request):
        """Body: { "mark_all_read": true } or { "id": 123 } to mark one."""
        if request.data.get('mark_all_read'):
            Notification.objects.filter(user=request.user).update(read=True)
            return Response({'message': 'All marked as read.'})
        nid = request.data.get('id')
        if nid:
            Notification.objects.filter(user=request.user, pk=nid).update(read=True)
            return Response({'message': 'Marked as read.'})
        return Response({'error': 'Provide mark_all_read or id.'}, status=status.HTTP_400_BAD_REQUEST)


class PostListCreateAPIView(APIView):
    """GET: list all posts (feed). POST: create a new post (multipart: content, media)."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request):
        posts = Post.objects.all().order_by('-created_at')[:50]
        serializer = PostSerializer(posts, many=True, context={'request': request})
        return Response(serializer.data)

    def post(self, request):
        content = request.data.get('content', '').strip()
        media_file = request.FILES.get('media')
        media_type = request.data.get('media_type')

        if not content and not media_file:
            return Response({'error': 'Post must have content or media.'}, status=status.HTTP_400_BAD_REQUEST)

        if media_file and not media_type:
            media_type = _infer_media_type(media_file.content_type)

        post = Post.objects.create(
            author=request.user,
            content=content,
            media=media_file or None,
            media_type=media_type or None,
        )
        serializer = PostSerializer(post, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class PostLikeToggleAPIView(APIView):
    """POST: toggle like. If not liked -> like (count+1). If liked -> unlike (count-1)."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, post_id):
        post = Post.objects.filter(pk=post_id).first()
        if not post:
            return Response({'error': 'Post not found.'}, status=status.HTTP_404_NOT_FOUND)
        like, created = PostLike.objects.get_or_create(user=request.user, post=post)
        if created:
            return Response({'liked': True, 'like_count': post.likes.count()}, status=status.HTTP_200_OK)
        like.delete()
        return Response({'liked': False, 'like_count': post.likes.count()}, status=status.HTTP_200_OK)


class PostCommentsAPIView(APIView):
    """GET: list comments. POST: add a comment."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, post_id):
        post = Post.objects.filter(pk=post_id).first()
        if not post:
            return Response({'error': 'Post not found.'}, status=status.HTTP_404_NOT_FOUND)
        comments = post.comments.order_by('created_at')
        serializer = PostCommentSerializer(comments, many=True, context={'request': request})
        return Response(serializer.data)

    def post(self, request, post_id):
        post = Post.objects.filter(pk=post_id).first()
        if not post:
            return Response({'error': 'Post not found.'}, status=status.HTTP_404_NOT_FOUND)
        content = (request.data.get('content') or '').strip()
        if not content:
            return Response({'error': 'Comment content is required.'}, status=status.HTTP_400_BAD_REQUEST)
        comment = PostComment.objects.create(author=request.user, post=post, content=content)
        serializer = PostCommentSerializer(comment, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class MyPostsAPIView(APIView):
    """GET: list posts by the current user, newest first."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        posts = Post.objects.filter(author=request.user).order_by('-created_at')
        serializer = PostSerializer(posts, many=True, context={'request': request})
        return Response(serializer.data)


class PostDetailAPIView(APIView):
    """GET: single post. PATCH: update (author only). DELETE: delete (author only)."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request, post_id):
        post = Post.objects.filter(pk=post_id).first()
        if not post:
            return Response({'error': 'Post not found.'}, status=status.HTTP_404_NOT_FOUND)
        serializer = PostSerializer(post, context={'request': request})
        return Response(serializer.data)

    def patch(self, request, post_id):
        post = Post.objects.filter(pk=post_id).first()
        if not post:
            return Response({'error': 'Post not found.'}, status=status.HTTP_404_NOT_FOUND)
        if post.author_id != request.user.id:
            return Response({'error': 'You can only edit your own posts.'}, status=status.HTTP_403_FORBIDDEN)
        content = request.data.get('content')
        if content is not None:
            post.content = content.strip()
        media_file = request.FILES.get('media')
        if media_file is not None:
            post.media = media_file
            post.media_type = _infer_media_type(media_file.content_type) or post.media_type
        if request.data.get('clear_media') == True:
            post.media = None
            post.media_type = None
        post.save(update_fields=['content', 'media', 'media_type'])
        serializer = PostSerializer(post, context={'request': request})
        return Response(serializer.data)

    def delete(self, request, post_id):
        post = Post.objects.filter(pk=post_id).first()
        if not post:
            return Response({'error': 'Post not found.'}, status=status.HTTP_404_NOT_FOUND)
        if post.author_id != request.user.id:
            return Response({'error': 'You can only delete your own posts.'}, status=status.HTTP_403_FORBIDDEN)
        post.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)