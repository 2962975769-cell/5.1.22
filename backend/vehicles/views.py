from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from django.db.models import Q
from django.utils import timezone
from core.views import BaseViewSet
from core.errors import ErrorCode, BusinessException
from core.permissions import DynamicPermissionMixin
from .models import Vehicle, MaintenanceRecord, VehicleSharing
from .serializers import (
    VehicleSerializer, MaintenanceRecordSerializer, VehicleSharingSerializer
)
from .services import (
    VehicleSharingService, VehicleMaintenanceService, VehicleStatusService
)


class VehicleViewSet(BaseViewSet):
    queryset = Vehicle.objects.all()
    serializer_class = VehicleSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return Vehicle.objects.all()
        return Vehicle.objects.filter(owner=user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @action(detail=False, methods=['get'])
    def available(self, request):
        vehicles = Vehicle.objects.filter(
            status='available',
            is_smart_vehicle=True
        ).select_related('owner')
        serializer = self.get_serializer(vehicles, many=True)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=True, methods=['get'])
    def maintenance_history(self, request, pk=None):
        vehicle = self.get_object()
        records = MaintenanceRecord.objects.filter(vehicle=vehicle).order_by('-service_date')
        serializer = MaintenanceRecordSerializer(records, many=True)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        new_status = request.data.get('status')
        
        vehicle = VehicleStatusService.update_status(
            vehicle_id=pk,
            user=request.user,
            status=new_status
        )
        
        return self.success_response(
            data={'status': new_status},
            message='状态更新成功'
        )
    
    @action(detail=True, methods=['get'])
    def sensor_overview(self, request, pk=None):
        overview = VehicleStatusService.get_sensor_overview(
            vehicle_id=pk,
            user=request.user
        )
        return self.success_response(data=overview, message='获取成功')


class MaintenanceRecordViewSet(BaseViewSet):
    queryset = MaintenanceRecord.objects.all()
    serializer_class = MaintenanceRecordSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return MaintenanceRecord.objects.all()
        return MaintenanceRecord.objects.filter(vehicle__owner=user)

    @action(detail=False, methods=['get'])
    def upcoming_maintenance(self, request):
        records = VehicleMaintenanceService.get_upcoming_maintenance(user=request.user)
        serializer = self.get_serializer(records, many=True)
        return self.success_response(data=serializer.data, message='获取成功')


class VehicleSharingViewSet(BaseViewSet):
    queryset = VehicleSharing.objects.all()
    serializer_class = VehicleSharingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return VehicleSharing.objects.all()
        return VehicleSharing.objects.filter(owner=user) | VehicleSharing.objects.filter(sharer=user)

    @action(detail=False, methods=['get'])
    def available_rides(self, request):
        rides = VehicleSharingService.get_available_rides(user=request.user)
        serializer = self.get_serializer(rides, many=True)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=True, methods=['post'])
    def join_ride(self, request, pk=None):
        sharing = VehicleSharingService.join_ride(
            sharing_id=pk,
            user=request.user
        )
        
        return self.success_response(
            data=VehicleSharingSerializer(sharing).data,
            message='成功加入行程'
        )

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        VehicleSharingService.cancel_ride(
            sharing_id=pk,
            user=request.user
        )
        
        return self.success_response(message='行程已取消')

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        rating = request.data.get('rating')
        feedback = request.data.get('feedback', '')
        
        if rating is not None:
            try:
                rating = float(rating)
            except (TypeError, ValueError):
                from core.errors import ValidationException
                raise ValidationException(message='评分格式无效')
        
        sharing = VehicleSharingService.complete_ride(
            sharing_id=pk,
            user=request.user,
            rating=rating,
            feedback=feedback
        )
        
        return self.success_response(message='行程已完成')

    @action(detail=True, methods=['post'])
    def rate(self, request, pk=None):
        rating = request.data.get('rating')
        feedback = request.data.get('feedback', '')
        
        if rating is None:
            from core.errors import ValidationException
            raise ValidationException(message='请提供评分')
        
        try:
            rating = float(rating)
        except (TypeError, ValueError):
            from core.errors import ValidationException
            raise ValidationException(message='评分格式无效')
        
        sharing = VehicleSharingService.rate_ride(
            sharing_id=pk,
            user=request.user,
            rating=rating,
            feedback=feedback
        )
        
        return self.success_response(
            data={'rating': rating, 'feedback': feedback},
            message='评价成功'
        )
    
    @action(detail=False, methods=['post'])
    def create_sharing(self, request):
        vehicle_id = request.data.get('vehicle_id')
        if not vehicle_id:
            from core.errors import ValidationException
            raise ValidationException(message='请选择车辆')
        
        sharing_data = {
            'sharing_type': request.data.get('sharing_type', 'carpool'),
            'start_location': request.data.get('start_location'),
            'end_location': request.data.get('end_location'),
            'start_latitude': request.data.get('start_latitude'),
            'start_longitude': request.data.get('start_longitude'),
            'end_latitude': request.data.get('end_latitude'),
            'end_longitude': request.data.get('end_longitude'),
            'start_time': request.data.get('start_time'),
            'end_time': request.data.get('end_time'),
            'estimated_distance': request.data.get('estimated_distance'),
            'estimated_duration': request.data.get('estimated_duration'),
            'price': request.data.get('price'),
        }
        
        sharing = VehicleSharingService.create_sharing(
            owner=request.user,
            vehicle_id=vehicle_id,
            data=sharing_data
        )
        
        return self.created_response(
            data=VehicleSharingSerializer(sharing).data,
            message='创建成功'
        )
