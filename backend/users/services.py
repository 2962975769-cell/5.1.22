from django.db import transaction
from django.db.models import F
from django.utils import timezone
from core.errors import (
    BusinessException, ErrorCode, NotFoundException,
    PermissionException, ConcurrencyException
)
from core.transactions import ConcurrencySafeCounter, atomic_transaction
from core.permissions import DynamicPermissionMixin
from .models import User, CreditHistory, DriverProfile


class UserService:
    @classmethod
    @atomic_transaction()
    def update_credit_score(cls, user_id, rating, description=None):
        try:
            user = User.objects.select_for_update().get(id=user_id)
        except User.DoesNotExist:
            raise NotFoundException(ErrorCode.USER_NOT_FOUND)
        
        if not (0 <= rating <= 5):
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                '评分必须在0-5之间'
            )
        
        user.total_ratings += 1
        
        weight = min(1.0, user.total_ratings / 100)
        score_change = (rating - 3) * 2
        
        old_score = user.credit_score
        user.credit_score = (
            old_score * (1 - weight * 0.1) + 
            (old_score + score_change) * weight * 0.1
        )
        
        user.credit_score = max(0.0, min(100.0, user.credit_score))
        user.save(update_fields=['credit_score', 'total_ratings'])
        
        CreditHistory.objects.create(
            user=user,
            rating=rating,
            score_change=score_change,
            new_score=user.credit_score,
            description=description or f'收到{rating}星评价'
        )
        
        return {
            'old_score': old_score,
            'new_score': user.credit_score,
            'score_change': score_change
        }
    
    @classmethod
    @atomic_transaction()
    def update_driver_status(cls, user, status):
        valid_statuses = ['available', 'busy', 'offline', 'break']
        if status not in valid_statuses:
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                f'无效的状态值，有效值为: {valid_statuses}'
            )
        
        try:
            profile = DriverProfile.objects.select_for_update().get(user=user)
        except DriverProfile.DoesNotExist:
            profile = DriverProfile.objects.create(user=user)
        
        profile.current_status = status
        if status != 'offline':
            profile.last_online = timezone.now()
        profile.save(update_fields=['current_status', 'last_online'])
        
        return profile
    
    @classmethod
    @atomic_transaction()
    def update_driver_location(cls, user, latitude, longitude, location=None):
        try:
            profile = DriverProfile.objects.select_for_update().get(user=user)
        except DriverProfile.DoesNotExist:
            profile = DriverProfile.objects.create(user=user)
        
        profile.current_latitude = latitude
        profile.current_longitude = longitude
        profile.current_location = location
        profile.save(update_fields=['current_latitude', 'current_longitude', 'current_location'])
        
        return profile
    
    @classmethod
    def get_available_drivers(cls, min_credit_score=70.0):
        drivers = DriverProfile.objects.filter(
            current_status='available',
            user__credit_score__gte=min_credit_score
        ).select_related('user').order_by('-user__credit_score')
        
        return drivers
    
    @classmethod
    def get_drivers_nearby(cls, latitude, longitude, radius_km=5.0, min_credit_score=70.0):
        from geopy.distance import geodesic
        
        drivers = cls.get_available_drivers(min_credit_score)
        nearby_drivers = []
        
        for driver in drivers:
            if driver.current_latitude and driver.current_longitude:
                distance = geodesic(
                    (latitude, longitude),
                    (driver.current_latitude, driver.current_longitude)
                ).km
                
                if distance <= radius_km:
                    estimated_arrival = int(distance * 3)
                    nearby_drivers.append({
                        'driver': driver,
                        'distance': distance,
                        'estimated_arrival': estimated_arrival
                    })
        
        nearby_drivers.sort(key=lambda x: (x['distance'], -x['driver'].user.credit_score))
        return nearby_drivers


class CreditService:
    MIN_SCORE = 0.0
    MAX_SCORE = 100.0
    BASE_SCORE = 100.0
    
    @classmethod
    def calculate_score_change(cls, rating):
        if rating >= 4.5:
            return 2.0
        elif rating >= 3.5:
            return 1.0
        elif rating >= 2.5:
            return 0.0
        elif rating >= 1.5:
            return -1.0
        else:
            return -2.0
    
    @classmethod
    def get_credit_level(cls, score):
        if score >= 90:
            return 'excellent', '优秀'
        elif score >= 80:
            return 'good', '良好'
        elif score >= 70:
            return 'fair', '一般'
        elif score >= 60:
            return 'needs_improvement', '需要改进'
        else:
            return 'poor', '差'
    
    @classmethod
    def can_access_service(cls, user, min_score=70.0):
        if user.user_type == 'admin':
            return True
        return user.credit_score >= min_score
    
    @classmethod
    @atomic_transaction()
    def adjust_credit_score(cls, user, adjustment, reason):
        try:
            user_ref = User.objects.select_for_update().get(id=user.id)
        except User.DoesNotExist:
            raise NotFoundException(ErrorCode.USER_NOT_FOUND)
        
        old_score = user_ref.credit_score
        new_score = old_score + adjustment
        new_score = max(cls.MIN_SCORE, min(cls.MAX_SCORE, new_score))
        
        user_ref.credit_score = new_score
        user_ref.save(update_fields=['credit_score'])
        
        CreditHistory.objects.create(
            user=user_ref,
            rating=3.0 + adjustment / 2,
            score_change=adjustment,
            new_score=new_score,
            description=reason
        )
        
        return {
            'old_score': old_score,
            'new_score': new_score,
            'adjustment': adjustment
        }
