from django.db import transaction
from django.db.models import F
from django.utils import timezone
from core.errors import (
    BusinessException, ErrorCode, NotFoundException,
    PermissionException, ConcurrencyException
)
from core.transactions import ConcurrencySafeCounter, atomic_transaction
from core.permissions import DynamicPermissionMixin
from .models import (
    CommunityEvent, EventRegistration, EventComment, EventLike, EventFavorite,
    CommunityPost, PostComment, PostLike
)
from users.models import User


class EventService:
    @classmethod
    @atomic_transaction()
    def register_event(cls, event_id, user, guest_count=0, notes=None):
        try:
            event = CommunityEvent.objects.select_for_update().get(id=event_id)
        except CommunityEvent.DoesNotExist:
            raise NotFoundException(ErrorCode.EVENT_NOT_FOUND)
        
        if EventRegistration.objects.filter(event=event, user=user).exists():
            raise BusinessException(ErrorCode.EVENT_ALREADY_REGISTERED)
        
        cls._validate_registration(event, user)
        
        if event.current_participants + 1 + guest_count > event.max_participants:
            registration_status = 'waiting_list'
        else:
            registration_status = 'confirmed'
        
        registration = EventRegistration.objects.create(
            event=event,
            user=user,
            guest_count=guest_count,
            notes=notes,
            status=registration_status
        )
        
        event.current_participants = F('current_participants') + 1 + guest_count
        event.save(update_fields=['current_participants'])
        
        return registration
    
    @classmethod
    def _validate_registration(cls, event, user):
        now = timezone.now()
        
        if now < event.registration_start_time:
            raise BusinessException(
                ErrorCode.EVENT_REGISTRATION_CLOSED,
                "报名尚未开始"
            )
        
        if now > event.registration_end_time:
            raise BusinessException(
                ErrorCode.EVENT_REGISTRATION_CLOSED,
                "报名已截止"
            )
        
        if event.status not in ['registration_open']:
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                "该活动不允许报名"
            )
        
        if event.min_credit_score > user.credit_score and user.user_type != 'admin':
            raise PermissionException(
                ErrorCode.INSUFFICIENT_CREDIT_SCORE,
                required=event.min_credit_score
            )
    
    @classmethod
    @atomic_transaction()
    def cancel_registration(cls, event_id, user):
        try:
            event = CommunityEvent.objects.select_for_update().get(id=event_id)
        except CommunityEvent.DoesNotExist:
            raise NotFoundException(ErrorCode.EVENT_NOT_FOUND)
        
        try:
            registration = EventRegistration.objects.select_for_update().get(
                event=event,
                user=user
            )
        except EventRegistration.DoesNotExist:
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                "您未报名该活动"
            )
        
        if registration.status not in ['confirmed', 'pending', 'waiting_list']:
            raise BusinessException(
                ErrorCode.EVENT_CANCEL_NOT_ALLOWED,
                "无法取消该报名"
            )
        
        total_people = registration.total_people
        registration.status = 'cancelled'
        registration.save(update_fields=['status'])
        
        event.current_participants = F('current_participants') - total_people
        event.current_participants = F('current_participants') + Max(F('current_participants'), 0)
        event.save(update_fields=['current_participants'])
        
        return registration
    
    @classmethod
    @atomic_transaction()
    def toggle_like(cls, event_id, user):
        try:
            event = CommunityEvent.objects.get(id=event_id)
        except CommunityEvent.DoesNotExist:
            raise NotFoundException(ErrorCode.EVENT_NOT_FOUND)
        
        like, created = EventLike.objects.get_or_create(
            event=event,
            user=user
        )
        
        if created:
            event.like_count = F('like_count') + 1
            is_liked = True
        else:
            like.delete()
            event.like_count = F('like_count') - 1
            event.like_count = Max(F('like_count'), 0)
            is_liked = False
        
        event.save(update_fields=['like_count'])
        
        return {'is_liked': is_liked, 'like_count': event.like_count}
    
    @classmethod
    @atomic_transaction()
    def toggle_favorite(cls, event_id, user):
        try:
            event = CommunityEvent.objects.get(id=event_id)
        except CommunityEvent.DoesNotExist:
            raise NotFoundException(ErrorCode.EVENT_NOT_FOUND)
        
        favorite, created = EventFavorite.objects.get_or_create(
            event=event,
            user=user
        )
        
        if not created:
            favorite.delete()
            is_favorited = False
        else:
            is_favorited = True
        
        return {'is_favorited': is_favorited}
    
    @classmethod
    def check_in(cls, registration_id, operator):
        try:
            registration = EventRegistration.objects.select_for_update().get(id=registration_id)
        except EventRegistration.DoesNotExist:
            raise NotFoundException(ErrorCode.RESOURCE_NOT_FOUND)
        
        event = registration.event
        if event.organizer != operator and operator.user_type != 'admin':
            raise PermissionException(
                ErrorCode.RESOURCE_ACCESS_DENIED,
                "只有活动组织者可以签到"
            )
        
        if registration.is_checked_in:
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                "该用户已签到"
            )
        
        registration.is_checked_in = True
        registration.check_in_time = timezone.now()
        registration.status = 'attended'
        registration.save(update_fields=['is_checked_in', 'check_in_time', 'status'])
        
        return registration
    
    @classmethod
    def get_event_stats(cls, event_id, user):
        try:
            event = CommunityEvent.objects.get(id=event_id)
        except CommunityEvent.DoesNotExist:
            raise NotFoundException(ErrorCode.EVENT_NOT_FOUND)
        
        if event.organizer != user and user.user_type != 'admin':
            raise PermissionException(ErrorCode.RESOURCE_ACCESS_DENIED)
        
        from django.db.models import Avg
        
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
        
        return stats


class EventCommentService:
    @classmethod
    @atomic_transaction()
    def create_comment(cls, event_id, user, content, images=None):
        try:
            event = CommunityEvent.objects.get(id=event_id)
        except CommunityEvent.DoesNotExist:
            raise NotFoundException(ErrorCode.EVENT_NOT_FOUND)
        
        if not content or not content.strip():
            raise BusinessException(ErrorCode.MISSING_REQUIRED_FIELD, field='content')
        
        comment = EventComment.objects.create(
            event=event,
            user=user,
            content=content.strip(),
            images=images
        )
        
        return comment
    
    @classmethod
    @atomic_transaction()
    def reply_comment(cls, parent_id, user, content, images=None):
        try:
            parent = EventComment.objects.select_for_update().get(id=parent_id)
        except EventComment.DoesNotExist:
            raise NotFoundException(ErrorCode.RESOURCE_NOT_FOUND)
        
        if not content or not content.strip():
            raise BusinessException(ErrorCode.MISSING_REQUIRED_FIELD, field='content')
        
        reply = EventComment.objects.create(
            event=parent.event,
            user=user,
            parent=parent,
            content=content.strip(),
            images=images
        )
        
        parent.reply_count = F('reply_count') + 1
        parent.save(update_fields=['reply_count'])
        
        return reply
    
    @classmethod
    @atomic_transaction()
    def like_comment(cls, comment_id, user):
        try:
            comment = EventComment.objects.select_for_update().get(id=comment_id)
        except EventComment.DoesNotExist:
            raise NotFoundException(ErrorCode.RESOURCE_NOT_FOUND)
        
        comment.like_count = F('like_count') + 1
        comment.save(update_fields=['like_count'])
        
        return {'like_count': comment.like_count}


class PostService:
    @classmethod
    @atomic_transaction()
    def create_post(cls, user, data):
        post = CommunityPost.objects.create(
            author=user,
            **data
        )
        return post
    
    @classmethod
    @atomic_transaction()
    def update_post(cls, post_id, user, data):
        try:
            post = CommunityPost.objects.select_for_update().get(id=post_id)
        except CommunityPost.DoesNotExist:
            raise NotFoundException(ErrorCode.RESOURCE_NOT_FOUND)
        
        if post.author != user and user.user_type != 'admin':
            raise PermissionException(ErrorCode.RESOURCE_ACCESS_DENIED)
        
        for key, value in data.items():
            setattr(post, key, value)
        
        post.is_edited = True
        post.save()
        
        return post
    
    @classmethod
    @atomic_transaction()
    def toggle_like(cls, post_id, user):
        try:
            post = CommunityPost.objects.get(id=post_id)
        except CommunityPost.DoesNotExist:
            raise NotFoundException(ErrorCode.RESOURCE_NOT_FOUND)
        
        like, created = PostLike.objects.get_or_create(
            post=post,
            user=user
        )
        
        if created:
            post.like_count = F('like_count') + 1
            is_liked = True
        else:
            like.delete()
            post.like_count = F('like_count') - 1
            post.like_count = Max(F('like_count'), 0)
            is_liked = False
        
        post.save(update_fields=['like_count'])
        
        return {'is_liked': is_liked, 'like_count': post.like_count}
    
    @classmethod
    @atomic_transaction()
    def increment_view(cls, post_id):
        try:
            post = CommunityPost.objects.select_for_update().get(id=post_id)
        except CommunityPost.DoesNotExist:
            raise NotFoundException(ErrorCode.RESOURCE_NOT_FOUND)
        
        post.view_count = F('view_count') + 1
        post.save(update_fields=['view_count'])
        
        return {'view_count': post.view_count}


class PostCommentService:
    @classmethod
    @atomic_transaction()
    def create_comment(cls, post_id, user, content, images=None, reply_to_id=None):
        try:
            post = CommunityPost.objects.get(id=post_id)
        except CommunityPost.DoesNotExist:
            raise NotFoundException(ErrorCode.RESOURCE_NOT_FOUND)
        
        if not content or not content.strip():
            raise BusinessException(ErrorCode.MISSING_REQUIRED_FIELD, field='content')
        
        reply_to = None
        if reply_to_id:
            try:
                reply_to_comment = PostComment.objects.get(id=reply_to_id)
                reply_to = reply_to_comment.user
            except PostComment.DoesNotExist:
                pass
        
        comment = PostComment.objects.create(
            post=post,
            user=user,
            content=content.strip(),
            images=images,
            reply_to=reply_to
        )
        
        post.comment_count = F('comment_count') + 1
        post.last_comment_at = timezone.now()
        post.save(update_fields=['comment_count', 'last_comment_at'])
        
        return comment
    
    @classmethod
    @atomic_transaction()
    def reply_comment(cls, parent_id, user, content, images=None):
        try:
            parent = PostComment.objects.select_for_update().get(id=parent_id)
        except PostComment.DoesNotExist:
            raise NotFoundException(ErrorCode.RESOURCE_NOT_FOUND)
        
        if not content or not content.strip():
            raise BusinessException(ErrorCode.MISSING_REQUIRED_FIELD, field='content')
        
        reply = PostComment.objects.create(
            post=parent.post,
            user=user,
            parent=parent,
            content=content.strip(),
            images=images,
            reply_to=parent.user
        )
        
        parent.reply_count = F('reply_count') + 1
        parent.save(update_fields=['reply_count'])
        
        parent.post.comment_count = F('comment_count') + 1
        parent.post.last_comment_at = timezone.now()
        parent.post.save(update_fields=['comment_count', 'last_comment_at'])
        
        return reply
    
    @classmethod
    @atomic_transaction()
    def like_comment(cls, comment_id, user):
        try:
            comment = PostComment.objects.select_for_update().get(id=comment_id)
        except PostComment.DoesNotExist:
            raise NotFoundException(ErrorCode.RESOURCE_NOT_FOUND)
        
        comment.like_count = F('like_count') + 1
        comment.save(update_fields=['like_count'])
        
        return {'like_count': comment.like_count}


from django.db.models import Max
