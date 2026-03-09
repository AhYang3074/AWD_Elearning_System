from rest_framework import serializers
from .models import User, Post, PostLike, PostComment
from .validators import validate_email_domain, validate_password_length


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, min_length=8)

    class Meta:
        model = User
        fields = ['id', 'username', 'password', 'email', 'real_name', 'profile_photo', 'is_student', 'is_teacher']

    def validate_email(self, value):
        if value:
            validate_email_domain(value)
        return value

    def validate_password(self, value):
        validate_password_length(value)
        return value

    def validate(self, data):
        is_student = data.get('is_student', False)
        is_teacher = data.get('is_teacher', False)
        if is_student and is_teacher:
            raise serializers.ValidationError('A user cannot be both a student and a teacher.')
        if not is_student and not is_teacher:
            raise serializers.ValidationError('You must select either student or teacher.')
        return data

    def create(self, validated_data):
        username = validated_data['username'].upper()

        # create user
        user = User.objects.create_user(
            username=username,
            email=validated_data.get('email', ''),
            password=validated_data['password'],
            real_name=validated_data.get('real_name', ''),
            is_student=validated_data.get('is_student', False),
            is_teacher=validated_data.get('is_teacher', False),
            profile_photo=validated_data.get('profile_photo', None)
        )
        return user


class ProfileSerializer(serializers.ModelSerializer):
    """Read/update profile: real_name, username, email, profile_photo. No password."""
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'real_name', 'profile_photo', 'is_student', 'is_teacher']
        read_only_fields = ['id', 'is_student', 'is_teacher']

    def validate_email(self, value):
        if value:
            validate_email_domain(value)
        return value

    def update(self, instance, validated_data):
        if 'username' in validated_data:
            validated_data['username'] = validated_data['username'].upper()
        return super().update(instance, validated_data)


class PostCommentSerializer(serializers.ModelSerializer):
    author_name = serializers.ReadOnlyField(source='author.real_name')
    author_username = serializers.ReadOnlyField(source='author.username')
    author_photo_url = serializers.SerializerMethodField()

    class Meta:
        model = PostComment
        fields = ['id', 'author', 'author_name', 'author_username', 'author_photo_url', 'post', 'content', 'created_at']
        read_only_fields = ['author', 'post', 'created_at']

    def get_author_photo_url(self, obj):
        request = self.context.get('request')
        if obj.author.profile_photo:
            return request.build_absolute_uri(obj.author.profile_photo.url) if request else None
        return None


class PostSerializer(serializers.ModelSerializer):
    author_name = serializers.ReadOnlyField(source='author.real_name')
    author_username = serializers.ReadOnlyField(source='author.username')
    author_photo_url = serializers.SerializerMethodField()
    media_url = serializers.SerializerMethodField()
    like_count = serializers.SerializerMethodField()
    comment_count = serializers.SerializerMethodField()
    liked_by_me = serializers.SerializerMethodField()
    liked_by_preview = serializers.SerializerMethodField()
    comments = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = [
            'id', 'author', 'author_name', 'author_username', 'author_photo_url',
            'content', 'media_type', 'media_url', 'created_at',
            'like_count', 'comment_count', 'liked_by_me', 'liked_by_preview', 'comments'
        ]
        read_only_fields = ['author', 'created_at']

    def get_author_photo_url(self, obj):
        request = self.context.get('request')
        if obj.author.profile_photo:
            return request.build_absolute_uri(obj.author.profile_photo.url) if request else None
        return None

    def get_media_url(self, obj):
        request = self.context.get('request')
        if obj.media:
            return request.build_absolute_uri(obj.media.url) if request else None
        return None

    def get_like_count(self, obj):
        return obj.likes.count()

    def get_comment_count(self, obj):
        return obj.comments.count()

    def get_liked_by_preview(self, obj):
        first = obj.likes.select_related('user').first()
        if not first:
            return None
        return first.user.real_name or first.user.username

    def get_liked_by_me(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        return obj.likes.filter(user=request.user).exists()

    def get_comments(self, obj):
        comments = obj.comments.order_by('created_at')[:20]
        return PostCommentSerializer(comments, many=True, context=self.context).data