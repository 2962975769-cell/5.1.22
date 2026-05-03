from django.db import transaction
from django.db.models import F
from django.utils import timezone
from core.errors import (
    BusinessException, ErrorCode, NotFoundException,
    PermissionException, ConcurrencyException
)
from core.transactions import ConcurrencySafeCounter, atomic_transaction
from core.permissions import DynamicPermissionMixin
from .models import Vehicle, VehicleSharing, MaintenanceRecord
from users.models import User


class VehicleSharingService:
    @classmethod
    @atomic_transaction()
    def join_ride(cls, sharing_id, user):
        try:
            sharing = VehicleSharing.objects.select_for_update().get(id=sharing_id)
        except VehicleSharing.DoesNotExist:
            raise NotFoundException(ErrorCode.RESOURCE_NOT_FOUND)
        
        if sharing.user == user:
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                '不能加入自己发布的行程'
            )
        
        if sharing.sharer:
            raise BusinessException(
                ErrorCode.CONFLICT_ERROR,
                '该行程已被他人加入'
            )
        
        if sharing.status not in ['pending', 'confirmed']:
            raise BusinessException(
                ErrorCode.ORDER_STATUS_INVALID,
                '该行程不可加入'
            )
        
        if sharing.vehicle.status != 'available':
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                '车辆当前不可用'
            )
        
        sharing.sharer = user
        sharing.status = 'confirmed'
        sharing.save(update_fields=['sharer', 'status'])
        
        sharing.vehicle.status = 'in_use'
        sharing.vehicle.save(update_fields=['status'])
        
        return sharing
    
    @classmethod
    @atomic_transaction()
    def cancel_ride(cls, sharing_id, user):
        try:
            sharing = VehicleSharing.objects.select_for_update().get(id=sharing_id)
        except VehicleSharing.DoesNotExist:
            raise NotFoundException(ErrorCode.RESOURCE_NOT_FOUND)
        
        if sharing.user != user and sharing.sharer != user:
            raise PermissionException(
                ErrorCode.RESOURCE_ACCESS_DENIED,
                '您无权操作该行程'
            )
        
        if sharing.status not in ['pending', 'confirmed']:
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                '该行程不可取消'
            )
        
        sharing.status = 'cancelled'
        sharing.save(update_fields=['status'])
        
        if sharing.vehicle.status == 'in_use':
            sharing.vehicle.status = 'available'
            sharing.vehicle.save(update_fields=['status'])
        
        return sharing
    
    @classmethod
    @atomic_transaction()
    def complete_ride(cls, sharing_id, user, rating=None, feedback=None):
        try:
            sharing = VehicleSharing.objects.select_for_update().get(id=sharing_id)
        except VehicleSharing.DoesNotExist:
            raise NotFoundException(ErrorCode.RESOURCE_NOT_FOUND)
        
        if sharing.sharer != user and sharing.user != user:
            raise PermissionException(
                ErrorCode.RESOURCE_ACCESS_DENIED,
                '您无权操作该行程'
            )
        
        if sharing.status != 'in_progress':
            raise BusinessException(
                ErrorCode.ORDER_STATUS_INVALID,
                '该行程不可完成'
            )
        
        sharing.status = 'completed'
        sharing.save(update_fields=['status'])
        
        if sharing.vehicle.status == 'in_use':
            sharing.vehicle.status = 'available'
            sharing.vehicle.save(update_fields=['status'])
        
        if rating is not None:
            if not (0 <= rating <= 5):
                raise BusinessException(
                    ErrorCode.INVALID_OPERATION,
                    '评分必须在0-5之间'
                )
            sharing.rating = rating
            sharing.feedback = feedback
            sharing.save(update_fields=['rating', 'feedback'])
            
            if sharing.user:
                sharing.user.update_credit_score(rating)
        
        return sharing
    
    @classmethod
    def get_available_rides(cls, user=None):
        queryset = VehicleSharing.objects.filter(
            status='pending',
            sharing_type='carpool',
            start_time__gte=timezone.now()
        ).select_related('vehicle', 'owner')
        
        if user:
            queryset = queryset.exclude(owner=user)
        
        return queryset.order_by('start_time')
    
    @classmethod
    @atomic_transaction()
    def create_sharing(cls, owner, vehicle_id, data):
        try:
            vehicle = Vehicle.objects.select_for_update().get(id=vehicle_id)
        except Vehicle.DoesNotExist:
            raise NotFoundException(ErrorCode.VEHICLE_NOT_FOUND)
        
        if vehicle.owner != owner:
            raise PermissionException(
                ErrorCode.RESOURCE_ACCESS_DENIED,
                '您不是该车辆的所有者'
            )
        
        if vehicle.status != 'available':
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                '车辆当前不可用'
            )
        
        sharing = VehicleSharing.objects.create(
            owner=owner,
            vehicle=vehicle,
            **data
        )
        
        return sharing
    
    @classmethod
    @atomic_transaction()
    def rate_ride(cls, sharing_id, user, rating, feedback=''):
        try:
            sharing = VehicleSharing.objects.select_for_update().get(id=sharing_id)
        except VehicleSharing.DoesNotExist:
            raise NotFoundException(ErrorCode.RESOURCE_NOT_FOUND)
        
        if sharing.sharer != user and sharing.user != user:
            raise PermissionException(
                ErrorCode.RESOURCE_ACCESS_DENIED,
                '您无权评价该行程'
            )
        
        if sharing.status != 'completed':
            raise BusinessException(
                ErrorCode.ORDER_STATUS_INVALID,
                '只能对已完成的行程评价'
            )
        
        if not (0 <= rating <= 5):
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                '评分必须在0-5之间'
            )
        
        sharing.rating = rating
        sharing.feedback = feedback
        sharing.save(update_fields=['rating', 'feedback'])
        
        if sharing.user:
            sharing.user.update_credit_score(rating)
        
        return sharing


class VehicleMaintenanceService:
    @classmethod
    def create_record(cls, vehicle_id, user, data):
        try:
            vehicle = Vehicle.objects.get(id=vehicle_id)
        except Vehicle.DoesNotExist:
            raise NotFoundException(ErrorCode.VEHICLE_NOT_FOUND)
        
        if vehicle.owner != user:
            raise PermissionException(
                ErrorCode.RESOURCE_ACCESS_DENIED,
                '您不是该车辆的所有者'
            )
        
        record = MaintenanceRecord.objects.create(
            vehicle=vehicle,
            **data
        )
        
        return record
    
    @classmethod
    def get_upcoming_maintenance(cls, user=None):
        from datetime import timedelta
        
        now = timezone.now()
        threshold = now + timedelta(days=30)
        
        queryset = MaintenanceRecord.objects.filter(
            next_service_date__gte=now,
            next_service_date__lte=threshold
        ).select_related('vehicle')
        
        if user:
            queryset = queryset.filter(vehicle__owner=user)
        
        return queryset.order_by('next_service_date')


class VehicleStatusService:
    @classmethod
    @atomic_transaction()
    def update_status(cls, vehicle_id, user, status):
        valid_statuses = ['available', 'in_use', 'maintenance', 'unavailable']
        if status not in valid_statuses:
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                '无效的状态值'
            )
        
        try:
            vehicle = Vehicle.objects.select_for_update().get(id=vehicle_id)
        except Vehicle.DoesNotExist:
            raise NotFoundException(ErrorCode.VEHICLE_NOT_FOUND)
        
        if vehicle.owner != user and user.user_type != 'admin':
            raise PermissionException(
                ErrorCode.RESOURCE_ACCESS_DENIED,
                '您不是该车辆的所有者'
            )
        
        vehicle.status = status
        vehicle.save(update_fields=['status'])
        
        return vehicle
    
    @classmethod
    def get_sensor_overview(cls, vehicle_id, user=None):
        try:
            vehicle = Vehicle.objects.get(id=vehicle_id)
        except Vehicle.DoesNotExist:
            raise NotFoundException(ErrorCode.VEHICLE_NOT_FOUND)
        
        if user and vehicle.owner != user and user.user_type != 'admin':
            raise PermissionException(
                ErrorCode.RESOURCE_ACCESS_DENIED,
                '您无权查看该车辆的传感器数据'
            )
        
        from sensors.models import SensorData, TirePressure, BatteryStatus
        
        latest_sensor = SensorData.objects.filter(vehicle=vehicle).first()
        latest_battery = BatteryStatus.objects.filter(vehicle=vehicle).first()
        
        tire_pressures = {}
        positions = ['fl', 'fr', 'rl', 'rr']
        for pos in positions:
            tp = TirePressure.objects.filter(vehicle=vehicle, wheel_position=pos).first()
            if tp:
                tire_pressures[pos] = {
                    'position': pos,
                    'pressure': tp.pressure,
                    'temperature': tp.temperature,
                    'is_normal': tp.is_normal,
                    'warning_level': tp.warning_level
                }
        
        alerts = []
        
        if latest_battery:
            if latest_battery.health_status in ['poor', 'replace']:
                alerts.append({
                    'type': 'battery',
                    'level': 'warning',
                    'message': f'电池健康状态: {latest_battery.get_health_status_display()}'
                })
            if latest_battery.state_of_charge < 20:
                alerts.append({
                    'type': 'battery_low',
                    'level': 'critical',
                    'message': f'电量过低: {latest_battery.state_of_charge:.1f}%'
                })
        
        for key, tp in tire_pressures.items():
            if not tp['is_normal']:
                alerts.append({
                    'type': 'tire_pressure',
                    'level': tp['warning_level'],
                    'position': key,
                    'message': f'{key}胎压异常: {tp["pressure"]}bar'
                })
        
        return {
            'vehicle_id': vehicle.id,
            'plate_number': vehicle.plate_number,
            'brand': vehicle.brand,
            'model': vehicle.model,
            'status': vehicle.status,
            'last_update': latest_sensor.timestamp if latest_sensor else None,
            
            'battery': {
                'state_of_charge': latest_battery.state_of_charge if latest_battery else None,
                'voltage': latest_battery.voltage if latest_battery else None,
                'health_status': latest_battery.health_status if latest_battery else None,
                'is_charging': latest_battery.is_charging if latest_battery else None
            },
            
            'tire_pressures': list(tire_pressures.values()),
            'fuel_level': latest_sensor.fuel_level if latest_sensor else None,
            'current_speed': latest_sensor.speed if latest_sensor else None,
            'coolant_temp': latest_sensor.coolant_temp if latest_sensor else None,
            
            'alerts': alerts
        }
