from rest_framework import serializers
from .models import (
    CommunityCategory, CommunityEvent, EventRegistration,
    EventComment, EventLike, EventFavorite,
    CommunityPost, PostComment, PostLike
)
from users.serializers import UserSerializer


class CommunityCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = CommunityCategory
        fields = ['id', 'name', 'code', 'description', 'icon', 'color',
                  'sort_order', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class CommunityEventSerializer(serializers.ModelSerializer):
    category = CommunityCategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=CommunityCategory.objects.all(),
        source='category',
        write_only=True,
        required=False,
        allow_null=True
    )
    organizer = UserSerializer(read_only=True)
    event_type_display = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    audience_type_display = serializers.SerializerMethodField()
    is_registered = serializers.SerializerMethodField()
    registration_status = serializers.SerializerMethodField()
    
    class Meta:
        model = CommunityEvent
        fields = ['id', 'category', 'category_id', 'organizer',
                  'title', 'event_type', 'event_type_display',
                  'description', 'rich_content', 'cover_image', 'banner_image',
                  'location', 'latitude', 'longitude',
                  'start_time', 'end_time',
                  'registration_start_time', 'registration_end_time',
                  'max_participants', 'min_participants', 'current_participants',
                  'is_free', 'price', 'currency',
                  'audience_type', 'audience_type_display', 'min_credit_score',
                  'status', 'status_display', 'is_featured',
                  'view_count', 'like_count',
                  'contact_person', 'contact_phone', 'contact_wechat',
                  'tags', 'additional_info',
                  'is_registered', 'registration_status',
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'organizer', 'view_count', 'like_count',
                           'current_participants', 'created_at', 'updated_at']

    def get_event_type_display(self, obj):
        return obj.get_event_type_display()

    def get_status_display(self, obj):
        return obj.get_status_display()

    def get_audience_type_display(self, obj):
        return obj.get_audience_type_display()

    def get_is_registered(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return EventRegistration.objects.filter(event=obj, user=request.user).exists()
        return False

    def get_registration_status(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            registration = EventRegistration.objects.filter(event=obj, user=request.user).first()
            if registration:
                return registration.status
        return None

    def create(self, validated_data):
        validated_data['organizer'] = self.context['request'].user
        return super().create(validated_data)


class EventRegistrationSerializer(serializers.ModelSerializer):
    event = CommunityEventSerializer(read_only=True)
    event_id = serializers.PrimaryKeyRelatedField(
        queryset=CommunityEvent.objects.all(),
        source='event',
        write_only=True
    )
    user = UserSerializer(read_only=True)
    status_display = serializers.SerializerMethodField()
    
    class Meta:
        model = EventRegistration
        fields = ['id', 'event', 'event_id', 'user',
                  'status', 'status_display', 'registration_time',
                  'guest_count', 'total_people',
                  'notes', 'additional_info',
                  'check_in_time', 'is_checked_in',
                  'rating', 'feedback',
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'user', 'registration_time', 'total_people',
                           'check_in_time', 'is_checked_in', 'created_at', 'updated_at']

    def get_status_display(self, obj):
        return obj.get_status_display()

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class EventCommentSerializer(serializers.ModelSerializer):
    event = CommunityEventSerializer(read_only=True)
    user = UserSerializer(read_only=True)
    parent = serializers.PrimaryKeyRelatedField(read_only=True)
    replies = serializers.SerializerMethodField()
    
    class Meta:
        model = EventComment
        fields = ['id', 'event', 'user', 'parent', 'content',
                  'images', 'like_count', 'reply_count', 'replies',
                  'is_pinned', 'is_deleted', 'created_at', 'updated_at']
        read_only_fields = ['id', 'event', 'user', 'parent',
                           'like_count', 'reply_count', 'is_deleted',
                           'created_at', 'updated_at']

    def get_replies(self, obj):
        if obj.replies.exists():
            return EventCommentSerializer(obj.replies.all(), many=True, context=self.context).data
        return []

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class CommunityPostSerializer(serializers.ModelSerializer):
    category = CommunityCategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=CommunityCategory.objects.all(),
        source='category',
        write_only=True,
        required=False,
        allow_null=True
    )
    author = UserSerializer(read_only=True)
    post_type_display = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()
    
    class Meta:
        model = CommunityPost
        fields = ['id', 'category', 'category_id', 'author',
                  'title', 'post_type', 'post_type_display',
                  'content', 'rich_content', 'cover_image',
                  'images', 'videos',
                  'status', 'status_display', 'is_featured', 'is_edited',
                  'view_count', 'like_count', 'comment_count', 'share_count',
                  'tags', 'last_comment_at',
                  'is_liked',
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'author', 'is_edited', 'view_count',
                           'like_count', 'comment_count', 'share_count',
                           'last_comment_at', 'created_at', 'updated_at']

    def get_post_type_display(self, obj):
        return obj.get_post_type_display()

    def get_status_display(self, obj):
        return obj.get_status_display()

    def get_is_liked(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return PostLike.objects.filter(post=obj, user=request.user).exists()
        return False

    def create(self, validated_data):
        validated_data['author'] = self.context['request'].user
        return super().create(validated_data)

    def update(self, instance, validated_data):
        validated_data['is_edited'] = True
        return super().update(instance, validated_data)


class PostCommentSerializer(serializers.ModelSerializer):
    post = CommunityPostSerializer(read_only=True)
    user = UserSerializer(read_only=True)
    parent = serializers.PrimaryKeyRelatedField(read_only=True)
    reply_to = UserSerializer(read_only=True)
    replies = serializers.SerializerMethodField()
    
    class Meta:
        model = PostComment
        fields = ['id', 'post', 'user', 'parent', 'reply_to',
                  'content', 'images', 'like_count', 'reply_count', 'replies',
                  'is_deleted', 'created_at', 'updated_at']
        read_only_fields = ['id', 'post', 'user', 'parent', 'reply_to',
                           'like_count', 'reply_count', 'is_deleted',
                           'created_at', 'updated_at']

    def get_replies(self, obj):
        if obj.replies.exists():
            return PostCommentSerializer(obj.replies.all(), many=True, context=self.context).data
        return []

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class EventLikeSerializer(serializers.ModelSerializer):
    event = CommunityEventSerializer(read_only=True)
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = EventLike
        fields = ['id', 'event', 'user', 'created_at']
        read_only_fields = ['id', 'user', 'created_at']


class EventFavoriteSerializer(serializers.ModelSerializer):
    event = CommunityEventSerializer(read_only=True)
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = EventFavorite
        fields = ['id', 'event', 'user', 'created_at']
        read_only_fields = ['id', 'user', 'created_at']


class PostLikeSerializer(serializers.ModelSerializer):
    post = CommunityPostSerializer(read_only=True)
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = PostLike
        fields = ['id', 'post', 'user', 'created_at']
        read_only_fields = ['id', 'user', 'created_at']


class EventStatsSerializer(serializers.Serializer):
    event_id = serializers.IntegerField()
    total_registrations = serializers.IntegerField()
    confirmed_registrations = serializers.IntegerField()
    pending_registrations = serializers.IntegerField()
    cancelled_registrations = serializers.IntegerField()
    total_checked_in = serializers.IntegerField()
    avg_rating = serializers.FloatField(allow_null=True)
    comments_count = serializers.IntegerField()
    likes_count = serializers.IntegerField()
