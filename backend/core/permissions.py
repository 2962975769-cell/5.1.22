from rest_framework.permissions import BasePermission, IsAuthenticated
from core.errors import (
    PermissionException, ErrorCode, PlatformException
)
from functools import wraps


class IsOwnerOrAdmin(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.user.user_type == 'admin':
            return True
        owner_field = getattr(view, 'owner_field', 'owner')
        if hasattr(obj, owner_field):
            return getattr(obj, owner_field) == request.user
        if hasattr(obj, 'user'):
            return obj.user == request.user
        return False


class IsOrganizerOrAdmin(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.user.user_type == 'admin':
            return True
        if hasattr(obj, 'organizer'):
            return obj.organizer == request.user
        return False


class IsProviderOrAdmin(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.user.user_type == 'admin':
            return True
        if hasattr(obj, 'provider'):
            return obj.provider == request.user
        return False


class IsServiceProvider(BasePermission):
    def has_permission(self, request, view):
        return request.user.user_type in ['driver', 'service', 'admin']


class IsAdminUser(BasePermission):
    def has_permission(self, request, view):
        return request.user.user_type == 'admin'


class IsVerifiedUser(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_verified or request.user.user_type == 'admin'


class HasMinimumCreditScore(BasePermission):
    def __init__(self, min_score=70.0):
        self.min_score = min_score
    
    def has_permission(self, request, view):
        if request.user.user_type == 'admin':
            return True
        return request.user.credit_score >= self.min_score


class DynamicPermissionMixin:
    @classmethod
    def check_owner_or_admin(cls, request, obj, owner_field='owner'):
        if request.user.user_type == 'admin':
            return True
        if hasattr(obj, owner_field):
            if getattr(obj, owner_field) == request.user:
                return True
        if hasattr(obj, 'user'):
            if obj.user == request.user:
                return True
        raise PermissionException(
            ErrorCode.RESOURCE_ACCESS_DENIED,
            "您无权操作该资源"
        )
    
    @classmethod
    def check_min_credit_score(cls, user, min_score):
        if user.user_type == 'admin':
            return True
        if user.credit_score < min_score:
            raise PermissionException(
                ErrorCode.INSUFFICIENT_CREDIT_SCORE,
                required=min_score
            )
        return True
    
    @classmethod
    def check_user_type(cls, user, allowed_types):
        if user.user_type not in allowed_types and user.user_type != 'admin':
            raise PermissionException(
                ErrorCode.INSUFFICIENT_PRIVILEGES,
                f"需要以下角色之一: {', '.join(allowed_types)}"
            )
        return True
    
    @classmethod
    def check_organizer(cls, request, event):
        if request.user.user_type == 'admin':
            return True
        if event.organizer != request.user:
            raise PermissionException(
                ErrorCode.RESOURCE_ACCESS_DENIED,
                "只有活动组织者可以操作"
            )
        return True


def require_owner_or_admin(owner_field='owner'):
    def decorator(func):
        @wraps(func)
        def wrapper(self, request, *args, **kwargs):
            obj = self.get_object() if hasattr(self, 'get_object') else None
            if obj:
                DynamicPermissionMixin.check_owner_or_admin(request, obj, owner_field)
            return func(self, request, *args, **kwargs)
        return wrapper
    return decorator


def require_min_credit_score(min_score=70.0):
    def decorator(func):
        @wraps(func)
        def wrapper(self, request, *args, **kwargs):
            DynamicPermissionMixin.check_min_credit_score(request.user, min_score)
            return func(self, request, *args, **kwargs)
        return wrapper
    return decorator


def require_user_type(*allowed_types):
    def decorator(func):
        @wraps(func)
        def wrapper(self, request, *args, **kwargs):
            DynamicPermissionMixin.check_user_type(request.user, allowed_types)
            return func(self, request, *args, **kwargs)
        return wrapper
    return decorator
