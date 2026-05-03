from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from django.contrib.auth import get_user_model
from django.db import transaction
from core.views import BaseViewSet
from core.errors import (
    ErrorCode, BusinessException, NotFoundException,
    ValidationException
)
from core.transactions import atomic_transaction
from .models import CreditHistory, DriverProfile
from .serializers import (
    UserSerializer, UserRegisterSerializer, 
    CreditHistorySerializer, DriverProfileSerializer
)
from .services import UserService, CreditService

User = get_user_model()


class UserViewSet(BaseViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        if self.action == 'register':
            return [permissions.AllowAny()]
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == 'register':
            return UserRegisterSerializer
        return UserSerializer

    @atomic_transaction()
    @action(detail=False, methods=['post'], permission_classes=[permissions.AllowAny])
    def register(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return self.created_response(
            data=UserSerializer(user).data,
            message='注册成功'
        )

    @action(detail=False, methods=['get'])
    def me(self, request):
        serializer = self.get_serializer(request.user)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=True, methods=['get'])
    def credit_history(self, request, pk=None):
        user = self.get_object()
        history = CreditHistory.objects.filter(user=user).order_by('-created_at')
        serializer = CreditHistorySerializer(history, many=True)
        return self.success_response(data=serializer.data, message='获取成功')
    
    @action(detail=True, methods=['get'])
    def credit_level(self, request, pk=None):
        user = self.get_object()
        level_code, level_name = CreditService.get_credit_level(user.credit_score)
        return self.success_response(
            data={
                'credit_score': user.credit_score,
                'level_code': level_code,
                'level_name': level_name
            },
            message='获取成功'
        )


class DriverProfileViewSet(BaseViewSet):
    queryset = DriverProfile.objects.all()
    serializer_class = DriverProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if self.request.user.user_type == 'admin':
            return DriverProfile.objects.all()
        return DriverProfile.objects.filter(user=self.request.user)

    @action(detail=False, methods=['get'])
    def available_drivers(self, request):
        min_score = request.query_params.get('min_score', 70.0)
        try:
            min_score = float(min_score)
        except (TypeError, ValueError):
            raise ValidationException(message='无效的信用分阈值')
        
        drivers = UserService.get_available_drivers(min_credit_score=min_score)
        serializer = self.get_serializer(drivers, many=True)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=False, methods=['get'])
    def drivers_nearby(self, request):
        latitude = request.query_params.get('latitude')
        longitude = request.query_params.get('longitude')
        radius_km = request.query_params.get('radius_km', 5.0)
        min_score = request.query_params.get('min_score', 70.0)
        
        if not latitude or not longitude:
            raise ValidationException(message='请提供经纬度坐标')
        
        try:
            latitude = float(latitude)
            longitude = float(longitude)
            radius_km = float(radius_km)
            min_score = float(min_score)
        except (TypeError, ValueError):
            raise ValidationException(message='无效的参数格式')
        
        nearby = UserService.get_drivers_nearby(
            latitude=latitude,
            longitude=longitude,
            radius_km=radius_km,
            min_credit_score=min_score
        )
        
        result = []
        for item in nearby:
            data = DriverProfileSerializer(item['driver']).data
            data['distance'] = round(item['distance'], 2)
            data['estimated_arrival'] = item['estimated_arrival']
            result.append(data)
        
        return self.success_response(data=result, message='获取成功')

    @action(detail=False, methods=['post'])
    def update_my_status(self, request):
        new_status = request.data.get('status')
        if not new_status:
            raise ValidationException(message='请提供状态')
        
        profile = UserService.update_driver_status(
            user=request.user,
            status=new_status
        )
        
        return self.success_response(
            data={'status': new_status},
            message='状态更新成功'
        )

    @action(detail=False, methods=['post'])
    def update_my_location(self, request):
        latitude = request.data.get('latitude')
        longitude = request.data.get('longitude')
        location = request.data.get('location')
        
        if latitude is None or longitude is None:
            raise ValidationException(message='请提供经纬度坐标')
        
        try:
            latitude = float(latitude)
            longitude = float(longitude)
        except (TypeError, ValueError):
            raise ValidationException(message='无效的坐标格式')
        
        profile = UserService.update_driver_location(
            user=request.user,
            latitude=latitude,
            longitude=longitude,
            location=location
        )
        
        return self.success_response(
            data={
                'latitude': latitude,
                'longitude': longitude,
                'location': location
            },
            message='位置更新成功'
        )
    
    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        profile = self.get_object()
        new_status = request.data.get('status')
        
        if request.user != profile.user and request.user.user_type != 'admin':
            from core.errors import PermissionException
            raise PermissionException(ErrorCode.RESOURCE_ACCESS_DENIED)
        
        profile = UserService.update_driver_status(
            user=profile.user,
            status=new_status
        )
        
        return self.success_response(
            data={'status': new_status},
            message='状态更新成功'
        )

    @action(detail=True, methods=['post'])
    def update_location(self, request, pk=None):
        profile = self.get_object()
        
        if request.user != profile.user and request.user.user_type != 'admin':
            from core.errors import PermissionException
            raise PermissionException(ErrorCode.RESOURCE_ACCESS_DENIED)
        
        latitude = request.data.get('latitude')
        longitude = request.data.get('longitude')
        location = request.data.get('location')
        
        if latitude is None or longitude is None:
            raise ValidationException(message='请提供经纬度坐标')
        
        try:
            latitude = float(latitude)
            longitude = float(longitude)
        except (TypeError, ValueError):
            raise ValidationException(message='无效的坐标格式')
        
        profile = UserService.update_driver_location(
            user=profile.user,
            latitude=latitude,
            longitude=longitude,
            location=location
        )
        
        return self.success_response(
            data={
                'latitude': latitude,
                'longitude': longitude
            },
            message='位置更新成功'
        )
