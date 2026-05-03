from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from django.db.models import Q, Count
from django.utils import timezone
from datetime import timedelta
import random
from core.views import BaseViewSet
from core.errors import (
    ErrorCode, BusinessException, NotFoundException,
    ValidationException, PermissionException
)
from core.transactions import atomic_transaction
from .models import (
    EmergencyContact, EmergencyAlert, RescueDispatch, 
    EmergencyLocationHistory, SOSButton
)
from .serializers import (
    EmergencyContactSerializer, EmergencyAlertSerializer, RescueDispatchSerializer,
    EmergencyLocationHistorySerializer, SOSButtonSerializer,
    NearbyEmergencyServiceSerializer, AlertOverviewSerializer
)
from .services import (
    EmergencyAlertService, EmergencyContactService,
    RescueDispatchService, SOSButtonService
)


class EmergencyContactViewSet(BaseViewSet):
    queryset = EmergencyContact.objects.all()
    serializer_class = EmergencyContactSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return EmergencyContactService.get_user_contacts(self.request.user)

    @action(detail=False, methods=['get'])
    def primary(self, request):
        primary = EmergencyContactService.get_primary_contact(request.user)
        if primary:
            serializer = self.get_serializer(primary)
            return self.success_response(data=serializer.data, message='获取成功')
        return self.success_response(data={}, message='未设置主要联系人')

    @action(detail=True, methods=['post'])
    def set_primary(self, request, pk=None):
        EmergencyContactService.update_contact(
            contact_id=pk,
            user=request.user,
            data={'is_primary': True}
        )
        return self.success_response(message='已设为主要联系人')
    
    def perform_create(self, serializer):
        data = serializer.validated_data
        contact = EmergencyContactService.create_contact(
            user=self.request.user,
            data=data
        )
        return contact


class EmergencyAlertViewSet(BaseViewSet):
    queryset = EmergencyAlert.objects.all()
    serializer_class = EmergencyAlertSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return EmergencyAlert.objects.all()
        return EmergencyAlert.objects.filter(user=user)

    @action(detail=False, methods=['post'])
    def trigger_sos(self, request):
        latitude = request.data.get('latitude')
        longitude = request.data.get('longitude')
        
        if latitude is None or longitude is None:
            raise ValidationException(message='请提供位置信息')
        
        data = {
            'latitude': latitude,
            'longitude': longitude,
            'alert_type': request.data.get('alert_type', 'other'),
            'severity': request.data.get('severity', 'critical'),
            'location_address': request.data.get('location_address', ''),
            'location_name': request.data.get('location_name', ''),
            'description': request.data.get('description', ''),
        }
        
        vehicle_id = request.data.get('vehicle_id')
        
        alert = EmergencyAlertService.create_alert(
            user=request.user,
            vehicle_id=vehicle_id,
            data=data
        )
        
        nearby_services = EmergencyAlertService.get_nearby_services(
            latitude=float(latitude),
            longitude=float(longitude)
        )
        
        return self.created_response(
            data={
                'alert': EmergencyAlertSerializer(alert).data,
                'nearby_services': nearby_services
            },
            message='SOS警报已触发'
        )

    @action(detail=False, methods=['get'])
    def active_alerts(self, request):
        user = request.user
        active_statuses = ['triggered', 'acknowledged', 'dispatched', 'in_progress']
        
        if user.user_type == 'admin':
            alerts = EmergencyAlert.objects.filter(status__in=active_statuses)
        else:
            alerts = EmergencyAlert.objects.filter(
                user=user,
                status__in=active_statuses
            )
        
        serializer = self.get_serializer(alerts, many=True)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=False, methods=['get'])
    def alert_history(self, request):
        days = request.query_params.get('days', 30)
        try:
            days = int(days)
        except (TypeError, ValueError):
            days = 30
        
        time_threshold = timezone.now() - timedelta(days=days)
        
        alerts = self.get_queryset().filter(
            created_at__gte=time_threshold
        ).order_by('-created_at')
        
        serializer = self.get_serializer(alerts, many=True)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=True, methods=['post'])
    def acknowledge(self, request, pk=None):
        alert = EmergencyAlertService.acknowledge_alert(
            alert_id=pk,
            user=request.user
        )
        return self.success_response(message='警报已确认')

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        alert = EmergencyAlertService.cancel_alert(
            alert_id=pk,
            user=request.user
        )
        return self.success_response(message='警报已取消')

    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        resolution = request.data.get('resolution', 'resolved')
        notes = request.data.get('notes', '')
        
        alert = EmergencyAlertService.resolve_alert(
            alert_id=pk,
            resolver=request.user,
            resolution=resolution,
            notes=notes
        )
        
        return self.success_response(
            data={'status': resolution},
            message='警报已处理'
        )

    @action(detail=False, methods=['get'])
    def nearby_services(self, request):
        latitude = request.query_params.get('latitude')
        longitude = request.query_params.get('longitude')
        
        if latitude is None or longitude is None:
            raise ValidationException(message='请提供位置信息')
        
        try:
            latitude = float(latitude)
            longitude = float(longitude)
        except (TypeError, ValueError):
            raise ValidationException(message='无效的坐标格式')
        
        services = EmergencyAlertService.get_nearby_services(latitude, longitude)
        serializer = NearbyEmergencyServiceSerializer(services, many=True)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=False, methods=['get'])
    def overview(self, request):
        if request.user.user_type != 'admin':
            raise PermissionException(
                ErrorCode.PERMISSION_DENIED,
                '只有管理员可查看概览'
            )
        
        overview = EmergencyAlertService.get_admin_overview()
        
        result = {
            'total_active': overview['total_active'],
            'by_severity': overview['by_severity'],
            'by_type': overview['by_type'],
            'recent_alerts': EmergencyAlertSerializer(overview['recent_alerts'], many=True).data
        }
        
        return self.success_response(data=result, message='获取成功')


class RescueDispatchViewSet(BaseViewSet):
    queryset = RescueDispatch.objects.all()
    serializer_class = RescueDispatchSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return RescueDispatch.objects.all()
        return RescueDispatch.objects.filter(alert__user=user)

    @action(detail=False, methods=['post'])
    def create_dispatch(self, request):
        if request.user.user_type not in ['admin', 'service']:
            raise PermissionException(
                ErrorCode.PERMISSION_DENIED,
                '只有管理员或服务人员可以调度'
            )
        
        alert_id = request.data.get('alert_id')
        if not alert_id:
            raise ValidationException(message='请提供alert_id')
        
        dispatch_data = {
            'service_type': request.data.get('service_type', 'road_assistance'),
            'service_provider': request.data.get('service_provider', '道路救援中心'),
            'contact_phone': request.data.get('contact_phone', '400-888-8888'),
            'assigned_team': request.data.get('assigned_team'),
            'team_contact': request.data.get('team_contact'),
            'estimated_arrival_time': request.data.get('estimated_arrival_time', 30),
            'notes': request.data.get('notes', ''),
        }
        
        dispatch = RescueDispatchService.create_dispatch(
            alert_id=alert_id,
            dispatcher=request.user,
            data=dispatch_data
        )
        
        return self.created_response(
            data=RescueDispatchSerializer(dispatch).data,
            message='调度已创建'
        )

    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        new_status = request.data.get('status')
        notes = request.data.get('notes', '')
        
        if not new_status:
            raise ValidationException(message='请提供状态')
        
        dispatch = RescueDispatchService.update_dispatch_status(
            dispatch_id=pk,
            status=new_status,
            notes=notes
        )
        
        return self.success_response(
            data={'status': new_status},
            message='状态已更新'
        )


class EmergencyLocationHistoryViewSet(BaseViewSet):
    queryset = EmergencyLocationHistory.objects.all()
    serializer_class = EmergencyLocationHistorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return EmergencyLocationHistory.objects.all()
        return EmergencyLocationHistory.objects.filter(alert__user=user)

    @action(detail=False, methods=['get'])
    def alert_locations(self, request):
        alert_id = request.query_params.get('alert_id')
        if not alert_id:
            raise ValidationException(message='请提供alert_id')
        
        locations = self.get_queryset().filter(alert_id=alert_id).order_by('timestamp')
        serializer = self.get_serializer(locations, many=True)
        return self.success_response(data=serializer.data, message='获取成功')


class SOSButtonViewSet(BaseViewSet):
    queryset = SOSButton.objects.all()
    serializer_class = SOSButtonSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return SOSButton.objects.all()
        return SOSButton.objects.filter(user=user)

    @action(detail=True, methods=['post'])
    def signal(self, request, pk=None):
        data = {
            'latitude': request.data.get('latitude'),
            'longitude': request.data.get('longitude'),
            'location_address': request.data.get('location_address', ''),
            'battery_level': request.data.get('battery_level'),
        }
        
        result = SOSButtonService.handle_signal(
            button_id=pk,
            data=data
        )
        
        if result.get('alert_triggered'):
            return self.created_response(
                data=result,
                message='SOS信号已接收，警报已触发'
            )
        
        return self.success_response(data=result, message='信号已接收')
