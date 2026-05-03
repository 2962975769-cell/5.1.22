from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q, Count, Avg
from django.utils import timezone
from datetime import timedelta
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


class CommunityCategoryViewSet(viewsets.ModelViewSet):
    queryset = CommunityCategory.objects.all()
    serializer_class = CommunityCategorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CommunityCategory.objects.filter(is_active=True).order_by('sort_order')


class CommunityEventViewSet(viewsets.ModelViewSet):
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
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def featured(self, request):
        events = self.get_queryset().filter(
            is_featured=True
        ).order_by('-created_at')
        serializer = self.get_serializer(events, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def my_events(self, request):
        user = request.user
        organized = CommunityEvent.objects.filter(organizer=user)
        registered = CommunityEvent.objects.filter(registrations__user=user)
        events = organized | registered
        events = events.distinct().order_by('-created_at')
        serializer = self.get_serializer(events, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def register(self, request, pk=None):
        event = self.get_object()
        
        if not event.is_registration_open():
            return Response({'error': '报名已结束或未开始'}, status=status.HTTP_400_BAD_REQUEST)
        
        if EventRegistration.objects.filter(event=event, user=request.user).exists():
            return Response({'error': '您已报名该活动'}, status=status.HTTP_400_BAD_REQUEST)
        
        if event.min_credit_score > request.user.credit_score:
            return Response({
                'error': f'信用分不足，需要至少{event.min_credit_score}分'
            }, status=status.HTTP_403_FORBIDDEN)
        
        guest_count = int(request.data.get('guest_count', 0))
        notes = request.data.get('notes', '')
        
        registration = EventRegistration.objects.create(
            event=event,
            user=request.user,
            guest_count=guest_count,
            notes=notes,
            status='confirmed' if event.current_participants < event.max_participants else 'waiting_list'
        )
        
        event.current_participants += 1 + guest_count
        event.save()
        
        return Response({
            'message': '报名成功',
            'registration': EventRegistrationSerializer(registration).data
        })

    @action(detail=True, methods=['post'])
    def cancel_registration(self, request, pk=None):
        event = self.get_object()
        
        try:
            registration = EventRegistration.objects.get(event=event, user=request.user)
        except EventRegistration.DoesNotExist:
            return Response({'error': '您未报名该活动'}, status=status.HTTP_404_NOT_FOUND)
        
        if registration.status not in ['confirmed', 'pending', 'waiting_list']:
            return Response({'error': '无法取消该报名'}, status=status.HTTP_400_BAD_REQUEST)
        
        registration.status = 'cancelled'
        registration.save()
        
        event.current_participants -= registration.total_people
        event.current_participants = max(0, event.current_participants)
        event.save()
        
        return Response({'message': '已取消报名'})

    @action(detail=True, methods=['post'])
    def like(self, request, pk=None):
        event = self.get_object()
        user = request.user
        
        like, created = EventLike.objects.get_or_create(event=event, user=user)
        
        if not created:
            like.delete()
            event.like_count -= 1
            event.save()
            return Response({'message': '已取消点赞', 'is_liked': False})
        
        event.like_count += 1
        event.save()
        return Response({'message': '点赞成功', 'is_liked': True})

    @action(detail=True, methods=['post'])
    def favorite(self, request, pk=None):
        event = self.get_object()
        user = request.user
        
        favorite, created = EventFavorite.objects.get_or_create(event=event, user=user)
        
        if not created:
            favorite.delete()
            return Response({'message': '已取消收藏', 'is_favorited': False})
        
        return Response({'message': '收藏成功', 'is_favorited': True})

    @action(detail=True, methods=['get'])
    def stats(self, request, pk=None):
        event = self.get_object()
        
        if event.organizer != request.user and request.user.user_type != 'admin':
            return Response({'error': '无权限查看'}, status=status.HTTP_403_FORBIDDEN)
        
        registrations = EventRegistration.objects.filter(event=event)
        
        stats = {
            'event_id': event.id,
            'total_registrations': registrations.count(),
            'confirmed_registrations': registrations.filter(status='confirmed').count(),
            'pending_registrations': registrations.filter(status='pending').count(),
            'cancelled_registrations': registrations.filter(status='cancelled').count(),
            'total_checked_in': registrations.filter(is_checked_in=True).count(),
            'avg_rating': registrations.exclude(rating=None).aggregate(Avg('rating'))['rating__avg'],
            'comments_count': event.comments.count(),
            'likes_count': event.like_count,
        }
        
        serializer = EventStatsSerializer(stats)
        return Response(serializer.data)


class EventRegistrationViewSet(viewsets.ModelViewSet):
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
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def check_in(self, request, pk=None):
        registration = self.get_object()
        
        event = registration.event
        if event.organizer != request.user and request.user.user_type != 'admin':
            return Response({'error': '无权限操作'}, status=status.HTTP_403_FORBIDDEN)
        
        if registration.is_checked_in:
            return Response({'error': '已签到'}, status=status.HTTP_400_BAD_REQUEST)
        
        registration.is_checked_in = True
        registration.check_in_time = timezone.now()
        registration.status = 'attended'
        registration.save()
        
        return Response({'message': '签到成功', 'check_in_time': registration.check_in_time})

    @action(detail=True, methods=['post'])
    def rate(self, request, pk=None):
        registration = self.get_object()
        
        if registration.user != request.user:
            return Response({'error': '无权限操作'}, status=status.HTTP_403_FORBIDDEN)
        
        if registration.status not in ['attended', 'completed']:
            return Response({'error': '只能对已参加的活动评价'}, status=status.HTTP_400_BAD_REQUEST)
        
        rating = float(request.data.get('rating'))
        feedback = request.data.get('feedback', '')
        
        if not (0 <= rating <= 5):
            return Response({'error': '评分必须在0-5之间'}, status=status.HTTP_400_BAD_REQUEST)
        
        registration.rating = rating
        registration.feedback = feedback
        registration.save()
        
        return Response({'message': '评价成功', 'rating': rating})


class EventCommentViewSet(viewsets.ModelViewSet):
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
            return Response({'error': '请提供event_id'}, status=status.HTTP_400_BAD_REQUEST)
        
        comments = self.get_queryset().filter(event_id=event_id, parent=None)
        serializer = self.get_serializer(comments, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def reply(self, request, pk=None):
        parent_comment = self.get_object()
        
        content = request.data.get('content')
        if not content:
            return Response({'error': '请提供评论内容'}, status=status.HTTP_400_BAD_REQUEST)
        
        reply = EventComment.objects.create(
            event=parent_comment.event,
            user=request.user,
            parent=parent_comment,
            content=content,
            images=request.data.get('images')
        )
        
        parent_comment.reply_count += 1
        parent_comment.save()
        
        return Response({
            'message': '回复成功',
            'comment': EventCommentSerializer(reply).data
        })

    @action(detail=True, methods=['post'])
    def like(self, request, pk=None):
        comment = self.get_object()
        comment.like_count += 1
        comment.save()
        return Response({'message': '点赞成功', 'like_count': comment.like_count})


class CommunityPostViewSet(viewsets.ModelViewSet):
    queryset = CommunityPost.objects.all()
    serializer_class = CommunityPostSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['post_type', 'status', 'category']

    def get_queryset(self):
        return CommunityPost.objects.filter(status='published')

    @action(detail=False, methods=['get'])
    def my_posts(self, request):
        posts = CommunityPost.objects.filter(author=request.user).order_by('-created_at')
        serializer = self.get_serializer(posts, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def featured(self, request):
        posts = self.get_queryset().filter(is_featured=True).order_by('-created_at')
        serializer = self.get_serializer(posts, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def hot(self, request):
        days = int(request.query_params.get('days', 7))
        time_threshold = timezone.now() - timedelta(days=days)
        
        posts = self.get_queryset().filter(
            created_at__gte=time_threshold
        ).order_by('-like_count', '-comment_count', '-view_count')[:20]
        
        serializer = self.get_serializer(posts, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def like(self, request, pk=None):
        post = self.get_object()
        user = request.user
        
        like, created = PostLike.objects.get_or_create(post=post, user=user)
        
        if not created:
            like.delete()
            post.like_count -= 1
            post.save()
            return Response({'message': '已取消点赞', 'is_liked': False})
        
        post.like_count += 1
        post.save()
        return Response({'message': '点赞成功', 'is_liked': True})

    @action(detail=True, methods=['post'])
    def view(self, request, pk=None):
        post = self.get_object()
        post.view_count += 1
        post.save()
        return Response({'view_count': post.view_count})


class PostCommentViewSet(viewsets.ModelViewSet):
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
            return Response({'error': '请提供post_id'}, status=status.HTTP_400_BAD_REQUEST)
        
        comments = self.get_queryset().filter(post_id=post_id, parent=None)
        serializer = self.get_serializer(comments, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def reply(self, request, pk=None):
        parent_comment = self.get_object()
        
        content = request.data.get('content')
        if not content:
            return Response({'error': '请提供评论内容'}, status=status.HTTP_400_BAD_REQUEST)
        
        reply_to_id = request.data.get('reply_to_id')
        reply_to = None
        if reply_to_id:
            try:
                reply_to_comment = PostComment.objects.get(id=reply_to_id)
                reply_to = reply_to_comment.user
            except PostComment.DoesNotExist:
                pass
        
        reply = PostComment.objects.create(
            post=parent_comment.post,
            user=request.user,
            parent=parent_comment,
            reply_to=reply_to,
            content=content,
            images=request.data.get('images')
        )
        
        parent_comment.reply_count += 1
        parent_comment.save()
        
        parent_comment.post.comment_count += 1
        parent_comment.post.last_comment_at = timezone.now()
        parent_comment.post.save()
        
        return Response({
            'message': '回复成功',
            'comment': PostCommentSerializer(reply).data
        })

    @action(detail=True, methods=['post'])
    def like(self, request, pk=None):
        comment = self.get_object()
        comment.like_count += 1
        comment.save()
        return Response({'message': '点赞成功', 'like_count': comment.like_count})
