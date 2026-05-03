from django.db import transaction
from django.db.models import F
from functools import wraps
import logging
from core.errors import ConcurrencyException, ErrorCode, PlatformException

logger = logging.getLogger(__name__)


def atomic_transaction(savepoint=True):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            with transaction.atomic():
                return func(*args, **kwargs)
        return wrapper
    return decorator


class OptimisticLockMixin:
    version_field = 'version'
    
    def update_with_lock(self, obj, **kwargs):
        version = getattr(obj, self.version_field)
        filter_kwargs = {
            'pk': obj.pk,
            self.version_field: version
        }
        
        update_kwargs = {
            self.version_field: F(self.version_field) + 1,
            **kwargs
        }
        
        updated_count = type(obj).objects.filter(**filter_kwargs).update(**update_kwargs)
        
        if updated_count == 0:
            raise ConcurrencyException(
                ErrorCode.VERSION_CONFLICT,
                "数据已被其他用户修改，请刷新后重试"
            )
        
        for key, value in update_kwargs.items():
            if hasattr(value, 'resolve_expression'):
                continue
            setattr(obj, key, value)
        
        return obj


class PessimisticLockMixin:
    @classmethod
    def get_for_update(cls, queryset, pk=None, select_for_update_kwargs=None):
        kwargs = select_for_update_kwargs or {'nowait': False}
        
        if pk:
            queryset = queryset.filter(pk=pk)
        
        return queryset.select_for_update(**kwargs).first()
    
    @classmethod
    def get_for_update_nowait(cls, queryset, pk=None):
        return cls.get_for_update(queryset, pk, {'nowait': True})


class ConcurrencySafeCounter:
    def __init__(self, model, field_name, pk_field='pk'):
        self.model = model
        self.field_name = field_name
        self.pk_field = pk_field
    
    def increment(self, instance_id, amount=1, max_value=None):
        with transaction.atomic():
            instance = self.model.objects.select_for_update().get(**{self.pk_field: instance_id})
            
            current_value = getattr(instance, self.field_name)
            new_value = current_value + amount
            
            if max_value is not None and new_value > max_value:
                from core.errors import ConcurrencyException, ErrorCode
                raise ConcurrencyException(
                    ErrorCode.OVERSOLD_ERROR,
                    f"超出最大限制: {max_value}"
                )
            
            setattr(instance, self.field_name, new_value)
            instance.save(update_fields=[self.field_name])
            
            return new_value
    
    def decrement(self, instance_id, amount=1, min_value=None):
        with transaction.atomic():
            instance = self.model.objects.select_for_update().get(**{self.pk_field: instance_id})
            
            current_value = getattr(instance, self.field_name)
            new_value = current_value - amount
            
            if min_value is not None and new_value < min_value:
                from core.errors import ConcurrencyException, ErrorCode
                raise ConcurrencyException(
                    ErrorCode.OVERSOLD_ERROR,
                    f"低于最小限制: {min_value}"
                )
            
            setattr(instance, self.field_name, new_value)
            instance.save(update_fields=[self.field_name])
            
            return new_value
    
    def try_reserve(self, instance_id, amount=1, max_value=None):
        try:
            return self.increment(instance_id, amount, max_value)
        except:
            return None


class TransactionalServiceMixin:
    @classmethod
    def execute_atomic(cls, func, *args, **kwargs):
        try:
            with transaction.atomic():
                return func(*args, **kwargs)
        except PlatformException:
            raise
        except Exception as e:
            logger.error(f"Transaction failed: {str(e)}", exc_info=True)
            from core.errors import PlatformException, ErrorCode
            raise PlatformException(
                ErrorCode.SYSTEM_ERROR,
                f"操作失败: {str(e)}"
            )


def handle_transaction_error(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except PlatformException:
            raise
        except Exception as e:
            logger.error(f"Error in {func.__name__}: {str(e)}", exc_info=True)
            from core.errors import PlatformException, ErrorCode
            raise PlatformException(
                ErrorCode.SYSTEM_ERROR,
                f"系统错误: {str(e)}"
            )
    return wrapper
