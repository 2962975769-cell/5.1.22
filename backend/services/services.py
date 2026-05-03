from django.db import transaction
from django.db.models import F
from django.utils import timezone
from core.errors import (
    BusinessException, ErrorCode, NotFoundException,
    PermissionException, ConcurrencyException
)
from core.transactions import ConcurrencySafeCounter, atomic_transaction
from core.permissions import DynamicPermissionMixin
from .models import ServiceType, ServiceOrder, ProviderAvailability
from users.models import User
from users.services import UserService


class OrderService:
    @classmethod
    @atomic_transaction()
    def create_order(cls, user, service_type_code, data):
        try:
            service_type = ServiceType.objects.select_for_update().get(
                code=service_type_code,
                is_active=True
            )
        except ServiceType.DoesNotExist:
            raise NotFoundException(
                ErrorCode.RESOURCE_NOT_FOUND,
                f'服务类型 {service_type_code} 不存在'
            )
        
        order = ServiceOrder.objects.create(
            user=user,
            service_type=service_type,
            status='pending',
            **data
        )
        
        return order
    
    @classmethod
    @atomic_transaction()
    def match_provider(cls, order_id, min_credit_score=70.0):
        try:
            order = ServiceOrder.objects.select_for_update().get(id=order_id)
        except ServiceOrder.DoesNotExist:
            raise NotFoundException(ErrorCode.ORDER_NOT_FOUND)
        
        if order.status != 'pending':
            raise BusinessException(
                ErrorCode.ORDER_STATUS_INVALID,
                '该订单不可匹配提供者'
            )
        
        available_providers = cls._find_available_providers(order, min_credit_score)
        
        if not available_providers:
            raise BusinessException(
                ErrorCode.NO_AVAILABLE_PROVIDERS,
                '当前没有可用的服务提供者'
            )
        
        provider = available_providers[0]
        order.provider = provider
        order.status = 'matched'
        order.matched_at = timezone.now()
        order.save(update_fields=['provider', 'status', 'matched_at'])
        
        cls._set_provider_busy(provider, order)
        
        return order
    
    @classmethod
    def _find_available_providers(cls, order, min_credit_score):
        service_type = order.service_type
        drivers = UserService.get_drivers_nearby(
            latitude=order.start_latitude,
            longitude=order.start_longitude,
            radius_km=5.0,
            min_credit_score=min_credit_score
        )
        
        if service_type.code == 'ride':
            return [item['driver'] for item in drivers]
        
        if service_type.code == 'chauffer':
            return [item['driver'] for item in drivers]
        
        if service_type.code == 'carpool':
            return [item['driver'] for item in drivers]
        
        return []
    
    @classmethod
    @atomic_transaction()
    def _set_provider_busy(cls, driver_profile, order):
        try:
            profile = ProviderAvailability.objects.select_for_update().get(
                provider=driver_profile.user,
                service_type=order.service_type
            )
        except ProviderAvailability.DoesNotExist:
            profile = ProviderAvailability.objects.create(
                provider=driver_profile.user,
                service_type=order.service_type,
                is_available=False
            )
        
        profile.is_available = False
        profile.save(update_fields=['is_available'])
        
        driver_profile.current_status = 'busy'
        driver_profile.save(update_fields=['current_status'])
    
    @classmethod
    @atomic_transaction()
    def accept_order(cls, order_id, provider):
        try:
            order = ServiceOrder.objects.select_for_update().get(id=order_id)
        except ServiceOrder.DoesNotExist:
            raise NotFoundException(ErrorCode.ORDER_NOT_FOUND)
        
        if order.provider != provider:
            raise PermissionException(
                ErrorCode.RESOURCE_ACCESS_DENIED,
                '您不是该订单的提供者'
            )
        
        if order.status != 'matched':
            raise BusinessException(
                ErrorCode.ORDER_STATUS_INVALID,
                '该订单不可接受'
            )
        
        order.status = 'accepted'
        order.accepted_at = timezone.now()
        order.save(update_fields=['status', 'accepted_at'])
        
        return order
    
    @classmethod
    @atomic_transaction()
    def start_service(cls, order_id, provider):
        try:
            order = ServiceOrder.objects.select_for_update().get(id=order_id)
        except ServiceOrder.DoesNotExist:
            raise NotFoundException(ErrorCode.ORDER_NOT_FOUND)
        
        if order.provider != provider:
            raise PermissionException(
                ErrorCode.RESOURCE_ACCESS_DENIED,
                '您不是该订单的提供者'
            )
        
        if order.status != 'accepted':
            raise BusinessException(
                ErrorCode.ORDER_STATUS_INVALID,
                '该订单不可开始服务'
            )
        
        order.status = 'in_progress'
        order.started_at = timezone.now()
        order.save(update_fields=['status', 'started_at'])
        
        return order
    
    @classmethod
    @atomic_transaction()
    def complete_order(cls, order_id, provider, rating=None, feedback=None):
        try:
            order = ServiceOrder.objects.select_for_update().get(id=order_id)
        except ServiceOrder.DoesNotExist:
            raise NotFoundException(ErrorCode.ORDER_NOT_FOUND)
        
        if order.provider != provider:
            raise PermissionException(
                ErrorCode.RESOURCE_ACCESS_DENIED,
                '您不是该订单的提供者'
            )
        
        if order.status != 'in_progress':
            raise BusinessException(
                ErrorCode.ORDER_STATUS_INVALID,
                '该订单不可完成'
            )
        
        order.status = 'completed'
        order.completed_at = timezone.now()
        order.save(update_fields=['status', 'completed_at'])
        
        cls._set_provider_available(provider, order.service_type)
        
        if rating is not None:
            if not (0 <= rating <= 5):
                raise BusinessException(
                    ErrorCode.INVALID_OPERATION,
                    '评分必须在0-5之间'
                )
            
            order.rating = rating
            order.feedback = feedback
            order.save(update_fields=['rating', 'feedback'])
            
            if order.provider:
                from users.services import UserService
                UserService.update_credit_score(
                    user_id=order.provider.id,
                    rating=rating,
                    description=f'完成订单 #{order.id} 获得{rating}星评价'
                )
        
        return order
    
    @classmethod
    @atomic_transaction()
    def _set_provider_available(cls, provider, service_type):
        try:
            profile = ProviderAvailability.objects.select_for_update().get(
                provider=provider,
                service_type=service_type
            )
            profile.is_available = True
            profile.save(update_fields=['is_available'])
        except ProviderAvailability.DoesNotExist:
            pass
        
        try:
            from users.models import DriverProfile
            driver_profile = DriverProfile.objects.select_for_update().get(user=provider)
            driver_profile.current_status = 'available'
            driver_profile.save(update_fields=['current_status'])
        except DriverProfile.DoesNotExist:
            pass
    
    @classmethod
    @atomic_transaction()
    def cancel_order(cls, order_id, user, reason=''):
        try:
            order = ServiceOrder.objects.select_for_update().get(id=order_id)
        except ServiceOrder.DoesNotExist:
            raise NotFoundException(ErrorCode.ORDER_NOT_FOUND)
        
        if order.user != user and order.provider != user:
            if user.user_type != 'admin':
                raise PermissionException(
                    ErrorCode.RESOURCE_ACCESS_DENIED,
                    '您无权取消该订单'
                )
        
        if order.status not in ['pending', 'matched', 'accepted']:
            raise BusinessException(
                ErrorCode.ORDER_STATUS_INVALID,
                '该订单不可取消'
            )
        
        old_provider = order.provider
        old_status = order.status
        
        order.status = 'cancelled'
        order.cancelled_at = timezone.now()
        order.cancellation_reason = reason
        order.save(update_fields=['status', 'cancelled_at', 'cancellation_reason'])
        
        if old_provider and old_status in ['matched', 'accepted']:
            cls._set_provider_available(old_provider, order.service_type)
        
        return order
    
    @classmethod
    @atomic_transaction()
    def rate_order(cls, order_id, user, rating, feedback=''):
        try:
            order = ServiceOrder.objects.select_for_update().get(id=order_id)
        except ServiceOrder.DoesNotExist:
            raise NotFoundException(ErrorCode.ORDER_NOT_FOUND)
        
        if order.user != user:
            raise PermissionException(
                ErrorCode.RESOURCE_ACCESS_DENIED,
                '只有订单用户可以评价'
            )
        
        if order.status != 'completed':
            raise BusinessException(
                ErrorCode.ORDER_STATUS_INVALID,
                '只能对已完成的订单评价'
            )
        
        if not (0 <= rating <= 5):
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                '评分必须在0-5之间'
            )
        
        order.rating = rating
        order.feedback = feedback
        order.save(update_fields=['rating', 'feedback'])
        
        if order.provider:
            from users.services import UserService
            UserService.update_credit_score(
                user_id=order.provider.id,
                rating=rating,
                description=f'订单 #{order.id} 获得{rating}星评价'
            )
        
        return order


class ServiceTypeService:
    @classmethod
    def get_active_types(cls):
        return ServiceType.objects.filter(is_active=True).order_by('order')
    
    @classmethod
    @atomic_transaction()
    def toggle_availability(cls, provider, service_type_code):
        try:
            service_type = ServiceType.objects.get(code=service_type_code)
        except ServiceType.DoesNotExist:
            raise NotFoundException(ErrorCode.RESOURCE_NOT_FOUND)
        
        try:
            availability = ProviderAvailability.objects.select_for_update().get(
                provider=provider,
                service_type=service_type
            )
            availability.is_available = not availability.is_available
            availability.save(update_fields=['is_available'])
        except ProviderAvailability.DoesNotExist:
            availability = ProviderAvailability.objects.create(
                provider=provider,
                service_type=service_type,
                is_available=True
            )
        
        return availability
