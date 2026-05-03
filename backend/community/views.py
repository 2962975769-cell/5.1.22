from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from django.db.models import Q, Count, Avg
from django.utils import timezone
from datetime import timedelta
from core.views import BaseViewSet
from core.errors import ErrorCode, BusinessException
from core.permissions import (
    IsOrganizerOrAdmin, require_owner_or_admin,
    DynamicPermissionMixin
)
from .models import (
    CommunityCategory, CommunityEvent, EventRegistration,
    EventComment, EventLike, EventFavorite,
    CommunityPost, PostComment, PostLike
)
from .serializers import (
    CommunityCategorySerializer, CommunityEventSerializer,
    EventRegistrationSerializer, EventCommentSerializer,
    EventLikeSerializer, EventFavoriteSerializer,
    CommunityPostSerializer, PostCommentSerializer,
    PostLikeSerializer, EventStatsSerializer
)
from .services import (
    EventService, EventCommentService,
    PostService, PostCommentService
)


class CommunityCategoryViewSet(BaseViewSet):
    queryset = CommunityCategory.objects.all()
    serializer_class = CommunityCategorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CommunityCategory.objects.filter(is_active=True).order_by('sort_order')


class CommunityEventViewSet(BaseViewSet):
    queryset = CommunityEvent.objects.all()
    serializer_class = CommunityEventSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['event_type', 'status', 'category']

    def get_queryset(self):
        queryset = CommunityEvent.objects.filter(
            Q(status__in=['published', 'registration_open', 'registration_closed', 'ongoing', 'completed'])
        )
        return queryset

    @action(detail=False, methods=['get'])
    def upcoming(self, request):
        now = timezone.now()
        events = self.get_queryset().filter(
            start_time__gte=now
        ).order_by('start_time')[:10]
        serializer = self.get_serializer(events, many=True)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=False, methods=['get'])
    def featured(self, request):
        events = self.get_queryset().filter(
            is_featured=True
        ).order_by('-created_at')
        serializer = self.get_serializer(events, many=True)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=False, methods=['get'])
    def my_events(self, request):
        user = request.user
        organized = CommunityEvent.objects.filter(organizer=user)
        registered = CommunityEvent.objects.filter(registrations__user=user)
        events = (organized | registered).distinct().order_by('-created_at')
        serializer = self.get_serializer(events, many=True)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=True, methods=['post'])
    def register(self, request, pk=None):
        guest_count = int(request.data.get('guest_count', 0))
        notes = request.data.get('notes', '')
        
        registration = EventService.register_event(
            event_id=pk,
            user=request.user,
            guest_count=guest_count,
            notes=notes
        )
        
        return self.created_response(
            data=EventRegistrationSerializer(registration).data,
            message='报名成功'
        )

    @action(detail=True, methods=['post'])
    def cancel_registration(self, request, pk=None):
        EventService.cancel_registration(
            event_id=pk,
            user=request.user
        )
        
        return self.success_response(message='已取消报名')

    @action(detail=True, methods=['post'])
    def like(self, request, pk=None):
        result = EventService.toggle_like(
            event_id=pk,
            user=request.user
        )
        
        message = '点赞成功' if result['is_liked'] else '已取消点赞'
        return self.success_response(
            data={'is_liked': result['is_liked']},
            message=message
        )

    @action(detail=True, methods=['post'])
    def favorite(self, request, pk=None):
        result = EventService.toggle_favorite(
            event_id=pk,
            user=request.user
        )
        
        message = '收藏成功' if result['is_favorited'] else '已取消收藏'
        return self.success_response(
            data={'is_favorited': result['is_favorited']},
            message=message
        )

    @action(detail=True, methods=['get'])
    def stats(self, request, pk=None):
        stats = EventService.get_event_stats(
            event_id=pk,
            user=request.user
        )
        
        serializer = EventStatsSerializer(stats)
        return self.success_response(data=serializer.data, message='获取成功')


class EventRegistrationViewSet(BaseViewSet):
    queryset = EventRegistration.objects.all()
    serializer_class = EventRegistrationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return EventRegistration.objects.all()
        return EventRegistration.objects.filter(
            Q(user=user) | Q(event__organizer=user)
        )

    @action(detail=False, methods=['get'])
    def my_registrations(self, request):
        status_filter = request.query_params.get('status')
        queryset = self.get_queryset().filter(user=request.user)
        
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=True, methods=['post'])
    def check_in(self, request, pk=None):
        registration = EventService.check_in(
            registration_id=pk,
            operator=request.user
        )
        
        return self.success_response(
            data={'check_in_time': registration.check_in_time},
            message='签到成功'
        )

    @action(detail=True, methods=['post'])
    def rate(self, request, pk=None):
        from django.db import transaction
        
        try:
            registration = EventRegistration.objects.select_for_update().get(id=pk)
        except EventRegistration.DoesNotExist:
            from core.errors import NotFoundException
            raise NotFoundException(ErrorCode.RESOURCE_NOT_FOUND)
        
        DynamicPermissionMixin.check_owner_or_admin(request, registration, 'user')
        
        if registration.status not in ['attended', 'completed']:
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                '只能对已参加的活动评价'
            )
        
        rating = request.data.get('rating')
        if rating is None:
            from core.errors import ValidationException
            raise ValidationException(message='请提供评分')
        
        try:
            rating = float(rating)
        except (TypeError, ValueError):
            from core.errors import ValidationException
            raise ValidationException(message='评分格式无效')
        
        if not (0 <= rating <= 5):
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                '评分必须在0-5之间'
            )
        
        feedback = request.data.get('feedback', '')
        
        registration.rating = rating
        registration.feedback = feedback
        registration.save()
        
        return self.success_response(
            data={'rating': rating},
            message='评价成功'
        )


class EventCommentViewSet(BaseViewSet):
    queryset = EventComment.objects.all()
    serializer_class = EventCommentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return EventComment.objects.filter(is_deleted=False)

    def perform_destroy(self, instance):
        instance.is_deleted = True
        instance.save()

    @action(detail=False, methods=['get'])
    def event_comments(self, request):
        event_id = request.query_params.get('event_id')
        if not event_id:
            from core.errors import ValidationException
            raise ValidationException(message='请提供event_id')
        
        comments = self.get_queryset().filter(event_id=event_id, parent=None)
        serializer = self.get_serializer(comments, many=True)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=True, methods=['post'])
    def reply(self, request, pk=None):
        content = request.data.get('content')
        if not content:
            from core.errors import ValidationException
            raise ValidationException(message='请提供评论内容')
        
        images = request.data.get('images')
        
        reply = EventCommentService.reply_comment(
            parent_id=pk,
            user=request.user,
            content=content,
            images=images
        )
        
        return self.created_response(
            data=EventCommentSerializer(reply).data,
            message='回复成功'
        )

    @action(detail=True, methods=['post'])
    def like(self, request, pk=None):
        result = EventCommentService.like_comment(
            comment_id=pk,
            user=request.user
        )
        
        return self.success_response(
            data={'like_count': result['like_count']},
            message='点赞成功'
        )


class CommunityPostViewSet(BaseViewSet):
    queryset = CommunityPost.objects.all()
    serializer_class = CommunityPostSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['post_type', 'status', 'category']

    def get_queryset(self):
        return CommunityPost.objects.filter(status='published')

    def perform_create(self, serializer):
        PostService.create_post(
            user=self.request.user,
            data=serializer.validated_data
        )

    @action(detail=False, methods=['get'])
    def my_posts(self, request):
        posts = CommunityPost.objects.filter(author=request.user).order_by('-created_at')
        serializer = self.get_serializer(posts, many=True)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=False, methods=['get'])
    def featured(self, request):
        posts = self.get_queryset().filter(is_featured=True).order_by('-created_at')
        serializer = self.get_serializer(posts, many=True)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=False, methods=['get'])
    def hot(self, request):
        days = int(request.query_params.get('days', 7))
        time_threshold = timezone.now() - timedelta(days=days)
        
        posts = self.get_queryset().filter(
            created_at__gte=time_threshold
        ).order_by('-like_count', '-comment_count', '-view_count')[:20]
        
        serializer = self.get_serializer(posts, many=True)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=True, methods=['post'])
    def like(self, request, pk=None):
        result = PostService.toggle_like(
            post_id=pk,
            user=request.user
        )
        
        message = '点赞成功' if result['is_liked'] else '已取消点赞'
        return self.success_response(
            data={'is_liked': result['is_liked']},
            message=message
        )

    @action(detail=True, methods=['post'])
    def view(self, request, pk=None):
        result = PostService.increment_view(post_id=pk)
        return self.success_response(
            data={'view_count': result['view_count']},
            message='操作成功'
        )


class PostCommentViewSet(BaseViewSet):
    queryset = PostComment.objects.all()
    serializer_class = PostCommentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return PostComment.objects.filter(is_deleted=False)

    def perform_destroy(self, instance):
        instance.is_deleted = True
        instance.save()

    @action(detail=False, methods=['get'])
    def post_comments(self, request):
        post_id = request.query_params.get('post_id')
        if not post_id:
            from core.errors import ValidationException
            raise ValidationException(message='请提供post_id')
        
        comments = self.get_queryset().filter(post_id=post_id, parent=None)
        serializer = self.get_serializer(comments, many=True)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=True, methods=['post'])
    def reply(self, request, pk=None):
        content = request.data.get('content')
        if not content:
            from core.errors import ValidationException
            raise ValidationException(message='请提供评论内容')
        
        images = request.data.get('images')
        reply_to_id = request.data.get('reply_to_id')
        
        reply = PostCommentService.reply_comment(
            parent_id=pk,
            user=request.user,
            content=content,
            images=images
        )
        
        return self.created_response(
            data=PostCommentSerializer(reply).data,
            message='回复成功'
        )

    @action(detail=True, methods=['post'])
    def like(self, request, pk=None):
        result = PostCommentService.like_comment(
            comment_id=pk,
            user=request.user
        )
        
        return self.success_response(
            data={'like_count': result['like_count']},
            message='点赞成功'
        )
