from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q, Count
from django.utils import timezone
from datetime import timedelta
import random
from .models import EmergencyContact, EmergencyAlert, RescueDispatch, EmergencyLocationHistory, SOSButton
from .serializers import (
    EmergencyContactSerializer, EmergencyAlertSerializer, RescueDispatchSerializer,
    EmergencyLocationHistorySerializer, SOSButtonSerializer,
    NearbyEmergencyServiceSerializer, AlertOverviewSerializer
)


class EmergencyContactViewSet(viewsets.ModelViewSet):
    queryset = EmergencyContact.objects.all()
    serializer_class = EmergencyContactSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return EmergencyContact.objects.filter(user=self.request.user)

    @action(detail=False, methods=['get'])
    def primary(self, request):
        primary = EmergencyContact.objects.filter(
            user=request.user,
            is_primary=True
        ).first()
        if primary:
            serializer = self.get_serializer(primary)
            return Response(serializer.data)
        return Response({'message': '未设置主要联系人'})

    @action(detail=True, methods=['post'])
    def set_primary(self, request, pk=None):
        contact = self.get_object()
        
        EmergencyContact.objects.filter(
            user=request.user,
            is_primary=True
        ).update(is_primary=False)
        
        contact.is_primary = True
        contact.save()
        
        return Response({'message': '已设为主要联系人'})


class EmergencyAlertViewSet(viewsets.ModelViewSet):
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
        alert_type = request.data.get('alert_type', 'other')
        description = request.data.get('description', '')
        vehicle_id = request.data.get('vehicle_id')
        
        if latitude is None or longitude is None:
            return Response({'error': '请提供位置信息'}, status=status.HTTP_400_BAD_REQUEST)
        
        alert = EmergencyAlert.objects.create(
            user=request.user,
            vehicle_id=vehicle_id if vehicle_id else None,
            alert_type=alert_type,
            severity='critical',
            status='triggered',
            latitude=float(latitude),
            longitude=float(longitude),
            location_address=request.data.get('location_address', ''),
            location_name=request.data.get('location_name', ''),
            description=description,
            is_manual_trigger=True
        )
        
        EmergencyLocationHistory.objects.create(
            alert=alert,
            latitude=float(latitude),
            longitude=float(longitude),
            location_address=request.data.get('location_address', ''),
            accuracy=request.data.get('accuracy')
        )
        
        contacts = EmergencyContact.objects.filter(
            user=request.user,
            notify_on_emergency=True
        )
        if contacts.exists():
            alert.contacts_notified = True
            alert.save()
        
        return Response({
            'message': 'SOS警报已触发',
            'alert': EmergencyAlertSerializer(alert).data,
            'nearby_services': alert.get_nearby_services()
        }, status=status.HTTP_201_CREATED)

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
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def alert_history(self, request):
        days = int(request.query_params.get('days', 30))
        time_threshold = timezone.now() - timedelta(days=days)
        
        alerts = self.get_queryset().filter(
            created_at__gte=time_threshold
        ).order_by('-created_at')
        
        serializer = self.get_serializer(alerts, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def acknowledge(self, request, pk=None):
        alert = self.get_object()
        
        if request.user.user_type not in ['admin', 'service']:
            return Response({'error': '无权限操作'}, status=status.HTTP_403_FORBIDDEN)
        
        if alert.status != 'triggered':
            return Response({'error': '该警报不可确认'}, status=status.HTTP_400_BAD_REQUEST)
        
        alert.status = 'acknowledged'
        alert.acknowledged_by = request.user
        alert.acknowledged_at = timezone.now()
        alert.save()
        
        return Response({'message': '警报已确认', 'alert_id': alert.id})

    @action(detail=True, methods=['post'])
    def update_location(self, request, pk=None):
        alert = self.get_object()
        
        latitude = request.data.get('latitude')
        longitude = request.data.get('longitude')
        
        if latitude is None or longitude is None:
            return Response({'error': '请提供位置信息'}, status=status.HTTP_400_BAD_REQUEST)
        
        alert.latitude = float(latitude)
        alert.longitude = float(longitude)
        alert.location_address = request.data.get('location_address', '')
        alert.save()
        
        EmergencyLocationHistory.objects.create(
            alert=alert,
            latitude=float(latitude),
            longitude=float(longitude),
            location_address=request.data.get('location_address', ''),
            accuracy=request.data.get('accuracy')
        )
        
        return Response({'message': '位置已更新'})

    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        alert = self.get_object()
        
        if alert.status in ['resolved', 'cancelled', 'false_alarm']:
            return Response({'error': '该警报已处理'}, status=status.HTTP_400_BAD_REQUEST)
        
        resolution = request.data.get('resolution', 'resolved')
        if resolution not in ['resolved', 'cancelled', 'false_alarm']:
            resolution = 'resolved'
        
        alert.status = resolution
        alert.resolved_at = timezone.now()
        alert.resolution_notes = request.data.get('notes', '')
        alert.save()
        
        return Response({
            'message': '警报已处理',
            'status': resolution
        })

    @action(detail=False, methods=['get'])
    def nearby_services(self, request):
        latitude = request.query_params.get('latitude')
        longitude = request.query_params.get('longitude')
        
        if latitude is None or longitude is None:
            return Response({'error': '请提供位置信息'}, status=status.HTTP_400_BAD_REQUEST)
        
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
        serializer = NearbyEmergencyServiceSerializer(services, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def overview(self, request):
        if request.user.user_type != 'admin':
            return Response(
                {'error': '只有管理员可查看概览'}, 
                status=status.HTTP_403_FORBIDDEN
            )
        
        active_statuses = ['triggered', 'acknowledged', 'dispatched', 'in_progress']
        
        active_alerts = EmergencyAlert.objects.filter(status__in=active_statuses)
        
        by_severity = active_alerts.values('severity').annotate(count=Count('id'))
        by_type = active_alerts.values('alert_type').annotate(count=Count('id'))
        
        severity_dict = {s['severity']: s['count'] for s in by_severity}
        type_dict = {t['alert_type']: t['count'] for t in by_type}
        
        recent_alerts = EmergencyAlert.objects.order_by('-created_at')[:10]
        
        overview = {
            'total_active': active_alerts.count(),
            'by_severity': severity_dict,
            'by_type': type_dict,
            'recent_alerts': EmergencyAlertSerializer(recent_alerts, many=True).data
        }
        
        return Response(overview)


class RescueDispatchViewSet(viewsets.ModelViewSet):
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
            return Response({'error': '无权限调度'}, status=status.HTTP_403_FORBIDDEN)
        
        alert_id = request.data.get('alert_id')
        try:
            alert = EmergencyAlert.objects.get(id=alert_id)
        except EmergencyAlert.DoesNotExist:
            return Response({'error': '警报不存在'}, status=status.HTTP_404_NOT_FOUND)
        
        dispatch = RescueDispatch.objects.create(
            alert=alert,
            service_type=request.data.get('service_type', 'road_assistance'),
            service_provider=request.data.get('service_provider', '道路救援中心'),
            contact_phone=request.data.get('contact_phone', '400-888-8888'),
            dispatcher=request.user,
            assigned_team=request.data.get('assigned_team'),
            team_contact=request.data.get('team_contact'),
            estimated_arrival_time=request.data.get('estimated_arrival_time', 30),
            status='dispatched'
        )
        
        alert.status = 'dispatched'
        alert.save()
        
        return Response({
            'message': '调度已创建',
            'dispatch': RescueDispatchSerializer(dispatch).data
        })

    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        dispatch = self.get_object()
        new_status = request.data.get('status')
        
        valid_statuses = ['dispatched', 'en_route', 'on_site', 'in_progress', 'completed', 'cancelled']
        if new_status not in valid_statuses:
            return Response({'error': '无效的状态'}, status=status.HTTP_400_BAD_REQUEST)
        
        dispatch.status = new_status
        
        if new_status == 'on_site':
            dispatch.actual_arrival_time = timezone.now()
        
        dispatch.save()
        
        if new_status in ['completed', 'cancelled']:
            alert = dispatch.alert
            if alert.status not in ['resolved', 'cancelled']:
                alert.status = 'in_progress' if new_status == 'completed' else 'cancelled'
                alert.save()
        
        return Response({'message': '状态已更新', 'status': new_status})


class EmergencyLocationHistoryViewSet(viewsets.ReadOnlyModelViewSet):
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
            return Response({'error': '请提供alert_id'}, status=status.HTTP_400_BAD_REQUEST)
        
        locations = self.get_queryset().filter(alert_id=alert_id).order_by('timestamp')
        serializer = self.get_serializer(locations, many=True)
        return Response(serializer.data)


class SOSButtonViewSet(viewsets.ModelViewSet):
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
        button = self.get_object()
        
        button.last_signal = timezone.now()
        button.battery_level = request.data.get('battery_level')
        button.save()
        
        latitude = request.data.get('latitude')
        longitude = request.data.get('longitude')
        
        if latitude and longitude and button.user:
            alert = EmergencyAlert.objects.create(
                user=button.user,
                vehicle=button.vehicle,
                alert_type='other',
                severity='critical',
                status='triggered',
                latitude=float(latitude),
                longitude=float(longitude),
                location_address=request.data.get('location_address', ''),
                is_manual_trigger=False,
                auto_trigger_reason='SOS按钮触发'
            )
            
            EmergencyLocationHistory.objects.create(
                alert=alert,
                latitude=float(latitude),
                longitude=float(longitude),
                location_address=request.data.get('location_address', '')
            )
            
            return Response({
                'message': 'SOS信号已接收，警报已触发',
                'alert_id': alert.id
            })
        
        return Response({'message': '信号已接收'})
