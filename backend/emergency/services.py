from django.db import transaction
from django.db.models import F, Count
from django.utils import timezone
from datetime import timedelta
import random
from core.errors import (
    BusinessException, ErrorCode, NotFoundException,
    PermissionException
)
from core.transactions import atomic_transaction
from .models import (
    EmergencyContact, EmergencyAlert, RescueDispatch, 
    EmergencyLocationHistory, SOSButton
)
from users.models import User
from vehicles.models import Vehicle


class EmergencyAlertService:
    @classmethod
    @atomic_transaction()
    def create_alert(cls, user, vehicle_id=None, data=None):
        if data is None:
            data = {}
        
        vehicle = None
        if vehicle_id:
            try:
                vehicle = Vehicle.objects.get(id=vehicle_id)
                if vehicle.owner != user and user.user_type != 'admin':
                    raise PermissionException(
                        ErrorCode.RESOURCE_ACCESS_DENIED,
                        '您不是该车辆的所有者'
                    )
            except Vehicle.DoesNotExist:
                raise NotFoundException(ErrorCode.VEHICLE_NOT_FOUND)
        
        latitude = data.get('latitude')
        longitude = data.get('longitude')
        
        if latitude is None or longitude is None:
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                '请提供位置信息'
            )
        
        alert = EmergencyAlert.objects.create(
            user=user,
            vehicle=vehicle,
            alert_type=data.get('alert_type', 'other'),
            severity=data.get('severity', 'critical'),
            status='triggered',
            latitude=float(latitude),
            longitude=float(longitude),
            location_address=data.get('location_address', ''),
            location_name=data.get('location_name', ''),
            description=data.get('description', ''),
            is_manual_trigger=True
        )
        
        EmergencyLocationHistory.objects.create(
            alert=alert,
            latitude=float(latitude),
            longitude=float(longitude),
            location_address=data.get('location_address', ''),
            accuracy=data.get('accuracy')
        )
        
        contacts = EmergencyContact.objects.filter(
            user=user,
            notify_on_emergency=True
        )
        if contacts.exists():
            alert.contacts_notified = True
            alert.save(update_fields=['contacts_notified'])
        
        return alert
    
    @classmethod
    @atomic_transaction()
    def cancel_alert(cls, alert_id, user):
        try:
            alert = EmergencyAlert.objects.select_for_update().get(id=alert_id)
        except EmergencyAlert.DoesNotExist:
            raise NotFoundException(
                ErrorCode.RESOURCE_NOT_FOUND,
                '求助记录不存在'
            )
        
        if alert.user != user and user.user_type != 'admin':
            raise PermissionException(
                ErrorCode.RESOURCE_ACCESS_DENIED,
                '您无权操作该求助记录'
            )
        
        if alert.status not in ['triggered', 'acknowledged']:
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                '只有活跃的求助可以取消'
            )
        
        alert.status = 'cancelled'
        alert.resolved_at = timezone.now()
        alert.resolution_notes = '用户主动取消求助'
        alert.save(update_fields=['status', 'resolved_at', 'resolution_notes'])
        
        return alert
    
    @classmethod
    @atomic_transaction()
    def acknowledge_alert(cls, alert_id, user):
        try:
            alert = EmergencyAlert.objects.select_for_update().get(id=alert_id)
        except EmergencyAlert.DoesNotExist:
            raise NotFoundException(
                ErrorCode.RESOURCE_NOT_FOUND,
                '求助记录不存在'
            )
        
        if user.user_type not in ['admin', 'service']:
            raise PermissionException(
                ErrorCode.PERMISSION_DENIED,
                '只有管理员或服务人员可以确认警报'
            )
        
        if alert.status != 'triggered':
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                '该警报不可确认'
            )
        
        alert.status = 'acknowledged'
        alert.acknowledged_by = user
        alert.acknowledged_at = timezone.now()
        alert.save(update_fields=['status', 'acknowledged_by', 'acknowledged_at'])
        
        return alert
    
    @classmethod
    @atomic_transaction()
    def resolve_alert(cls, alert_id, resolver, resolution='resolved', notes=''):
        try:
            alert = EmergencyAlert.objects.select_for_update().get(id=alert_id)
        except EmergencyAlert.DoesNotExist:
            raise NotFoundException(
                ErrorCode.RESOURCE_NOT_FOUND,
                '求助记录不存在'
            )
        
        if alert.status in ['resolved', 'cancelled', 'false_alarm']:
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                '该警报已处理'
            )
        
        valid_resolutions = ['resolved', 'cancelled', 'false_alarm']
        if resolution not in valid_resolutions:
            resolution = 'resolved'
        
        alert.status = resolution
        alert.resolved_at = timezone.now()
        alert.resolution_notes = notes
        alert.save(update_fields=['status', 'resolved_at', 'resolution_notes'])
        
        return alert
    
    @classmethod
    def get_user_alerts(cls, user, status=None):
        queryset = EmergencyAlert.objects.filter(user=user)
        if status:
            queryset = queryset.filter(status=status)
        return queryset.order_by('-created_at')
    
    @classmethod
    def get_active_alerts(cls):
        active_statuses = ['triggered', 'acknowledged', 'dispatched', 'in_progress']
        return EmergencyAlert.objects.filter(status__in=active_statuses).order_by('-created_at')
    
    @classmethod
    def get_admin_overview(cls):
        active_statuses = ['triggered', 'acknowledged', 'dispatched', 'in_progress']
        active_alerts = EmergencyAlert.objects.filter(status__in=active_statuses)
        
        by_severity = active_alerts.values('severity').annotate(count=Count('id'))
        by_type = active_alerts.values('alert_type').annotate(count=Count('id'))
        
        severity_dict = {s['severity']: s['count'] for s in by_severity}
        type_dict = {t['alert_type']: t['count'] for t in by_type}
        
        recent_alerts = EmergencyAlert.objects.order_by('-created_at')[:10]
        
        return {
            'total_active': active_alerts.count(),
            'by_severity': severity_dict,
            'by_type': type_dict,
            'recent_alerts': recent_alerts
        }
    
    @classmethod
    def get_nearby_services(cls, latitude, longitude):
        services = [
            {
                'service_type': 'police',
                'service_name': '警察局',
                'phone': '110',
                'distance': round(random.uniform(1, 5), 1),
                'estimated_arrival': random.randint(5, 15)
            },
            {
                'service_type': 'hospital',
                'service_name': '医院急救',
                'phone': '120',
                'distance': round(random.uniform(1, 6), 1),
                'estimated_arrival': random.randint(8, 20)
            },
            {
                'service_type': 'fire',
                'service_name': '消防',
                'phone': '119',
                'distance': round(random.uniform(2, 7), 1),
                'estimated_arrival': random.randint(10, 25)
            },
            {
                'service_type': 'road_assistance',
                'service_name': '道路救援',
                'phone': '400-888-8888',
                'distance': round(random.uniform(0.5, 3), 1),
                'estimated_arrival': random.randint(10, 30)
            }
        ]
        
        services.sort(key=lambda x: x['distance'])
        return services


class EmergencyContactService:
    @classmethod
    def create_contact(cls, user, data):
        existing_count = EmergencyContact.objects.filter(user=user).count()
        if existing_count >= 5:
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                '最多只能添加5个紧急联系人'
            )
        
        is_primary = data.get('is_primary', False)
        if is_primary:
            EmergencyContact.objects.filter(user=user, is_primary=True).update(is_primary=False)
        
        contact = EmergencyContact.objects.create(
            user=user,
            **data
        )
        
        return contact
    
    @classmethod
    @atomic_transaction()
    def update_contact(cls, contact_id, user, data):
        try:
            contact = EmergencyContact.objects.select_for_update().get(id=contact_id)
        except EmergencyContact.DoesNotExist:
            raise NotFoundException(
                ErrorCode.RESOURCE_NOT_FOUND,
                '紧急联系人不存在'
            )
        
        if contact.user != user:
            raise PermissionException(
                ErrorCode.RESOURCE_ACCESS_DENIED,
                '您不是该联系人的所有者'
            )
        
        is_primary = data.get('is_primary', contact.is_primary)
        if is_primary and not contact.is_primary:
            EmergencyContact.objects.filter(user=user, is_primary=True).update(is_primary=False)
        
        for key, value in data.items():
            setattr(contact, key, value)
        
        contact.save()
        
        return contact
    
    @classmethod
    def get_user_contacts(cls, user):
        return EmergencyContact.objects.filter(user=user).order_by('-is_primary', 'name')
    
    @classmethod
    def get_primary_contact(cls, user):
        return EmergencyContact.objects.filter(user=user, is_primary=True).first()


class RescueDispatchService:
    @classmethod
    @atomic_transaction()
    def create_dispatch(cls, alert_id, dispatcher, data):
        try:
            alert = EmergencyAlert.objects.select_for_update().get(id=alert_id)
        except EmergencyAlert.DoesNotExist:
            raise NotFoundException(
                ErrorCode.RESOURCE_NOT_FOUND,
                '求助记录不存在'
            )
        
        if alert.status not in ['triggered', 'acknowledged']:
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                '只能为活跃的求助创建调度'
            )
        
        dispatch = RescueDispatch.objects.create(
            alert=alert,
            dispatcher=dispatcher,
            service_type=data.get('service_type', 'road_assistance'),
            service_provider=data.get('service_provider', '道路救援中心'),
            contact_phone=data.get('contact_phone', '400-888-8888'),
            assigned_team=data.get('assigned_team'),
            team_contact=data.get('team_contact'),
            estimated_arrival_time=data.get('estimated_arrival_time', 30),
            status='dispatched',
            notes=data.get('notes', ''),
        )
        
        alert.status = 'dispatched'
        alert.save(update_fields=['status'])
        
        return dispatch
    
    @classmethod
    @atomic_transaction()
    def update_dispatch_status(cls, dispatch_id, status, notes=''):
        try:
            dispatch = RescueDispatch.objects.select_for_update().get(id=dispatch_id)
        except RescueDispatch.DoesNotExist:
            raise NotFoundException(
                ErrorCode.RESOURCE_NOT_FOUND,
                '调度记录不存在'
            )
        
        valid_statuses = ['pending', 'dispatched', 'en_route', 'on_site', 'in_progress', 'completed', 'cancelled']
        if status not in valid_statuses:
            raise BusinessException(
                ErrorCode.INVALID_OPERATION,
                f'无效的状态值，有效值为: {valid_statuses}'
            )
        
        dispatch.status = status
        
        if status == 'on_site':
            dispatch.actual_arrival_time = timezone.now()
        
        if notes:
            dispatch.notes = notes
        
        dispatch.save()
        
        if status in ['completed', 'cancelled']:
            try:
                alert = EmergencyAlert.objects.select_for_update().get(id=dispatch.alert.id)
                if alert.status not in ['resolved', 'cancelled', 'false_alarm']:
                    if status == 'completed':
                        alert.status = 'in_progress'
                    else:
                        alert.status = 'cancelled'
                    alert.save(update_fields=['status'])
            except EmergencyAlert.DoesNotExist:
                pass
        
        return dispatch


class SOSButtonService:
    @classmethod
    @atomic_transaction()
    def handle_signal(cls, button_id, data):
        try:
            button = SOSButton.objects.select_for_update().get(id=button_id)
        except SOSButton.DoesNotExist:
            raise NotFoundException(
                ErrorCode.RESOURCE_NOT_FOUND,
                'SOS按钮不存在'
            )
        
        button.last_signal = timezone.now()
        battery_level = data.get('battery_level')
        if battery_level is not None:
            button.battery_level = battery_level
        button.save(update_fields=['last_signal', 'battery_level'])
        
        latitude = data.get('latitude')
        longitude = data.get('longitude')
        
        if latitude and longitude and button.user:
            alert = EmergencyAlert.objects.create(
                user=button.user,
                vehicle=button.vehicle,
                alert_type='other',
                severity='critical',
                status='triggered',
                latitude=float(latitude),
                longitude=float(longitude),
                location_address=data.get('location_address', ''),
                is_manual_trigger=False,
                auto_trigger_reason='SOS按钮触发'
            )
            
            EmergencyLocationHistory.objects.create(
                alert=alert,
                latitude=float(latitude),
                longitude=float(longitude),
                location_address=data.get('location_address', '')
            )
            
            return {
                'alert_triggered': True,
                'alert_id': alert.id
            }
        
        return {
            'alert_triggered': False,
            'message': '信号已接收'
        }
