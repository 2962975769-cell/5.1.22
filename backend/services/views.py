from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from django.db.models import Q
from django.utils import timezone
from datetime import timedelta
from core.views import BaseViewSet
from core.errors import (
    ErrorCode, BusinessException, NotFoundException,
    ValidationException, PermissionException
)
from core.transactions import atomic_transaction
from .models import ServiceType, ServiceOrder, ServiceMatch, ProviderAvailability
from .serializers import (
    ServiceTypeSerializer, ServiceOrderSerializer, ServiceMatchSerializer,
    ProviderAvailabilitySerializer, NearbyProviderSerializer, PriceEstimateSerializer
)
from .services import OrderService, ServiceTypeService


class ServiceTypeViewSet(BaseViewSet):
    queryset = ServiceType.objects.all()
    serializer_class = ServiceTypeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ServiceType.objects.filter(is_active=True)
    
    @action(detail=False, methods=['get'])
    def active(self, request):
        types = ServiceTypeService.get_active_types()
        serializer = self.get_serializer(types, many=True)
        return self.success_response(data=serializer.data, message='获取成功')


class ServiceOrderViewSet(BaseViewSet):
    queryset = ServiceOrder.objects.all()
    serializer_class = ServiceOrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return ServiceOrder.objects.all()
        return ServiceOrder.objects.filter(Q(user=user) | Q(provider=user))

    @action(detail=False, methods=['get'])
    def my_orders(self, request):
        user = request.user
        status_filter = request.query_params.get('status')
        role = request.query_params.get('role')
        
        queryset = self.get_queryset()
        
        if role == 'customer':
            queryset = queryset.filter(user=user)
        elif role == 'provider':
            queryset = queryset.filter(provider=user)
        
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=False, methods=['get'])
    def active_orders(self, request):
        user = request.user
        active_statuses = ['pending', 'accepted', 'arrived', 'in_progress']
        queryset = self.get_queryset().filter(status__in=active_statuses)
        serializer = self.get_serializer(queryset, many=True)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=False, methods=['post'])
    def estimate_price(self, request):
        service_type_code = request.data.get('service_type')
        distance = request.data.get('distance', 0)
        duration = request.data.get('duration', 0)
        
        if not service_type_code:
            raise ValidationException(message='请提供服务类型')
        
        try:
            distance = float(distance)
            duration = int(duration)
        except (TypeError, ValueError):
            raise ValidationException(message='无效的参数格式')
        
        try:
            service_type = ServiceType.objects.get(code=service_type_code, is_active=True)
        except ServiceType.DoesNotExist:
            raise NotFoundException(ErrorCode.RESOURCE_NOT_FOUND, '服务类型不存在')
        
        base_price = float(service_type.base_price)
        distance_price = distance * float(service_type.price_per_km)
        time_price = duration * float(service_type.price_per_minute)
        
        hour = timezone.now().hour
        dynamic_surge = 1.0
        if 7 <= hour < 9 or 17 <= hour < 19:
            dynamic_surge = 1.5
        
        total_price = (base_price + distance_price + time_price) * dynamic_surge
        
        estimate = {
            'service_type': service_type_code,
            'service_type_name': service_type.name,
            'estimated_distance': distance,
            'estimated_duration': duration,
            'base_price': round(base_price, 2),
            'distance_price': round(distance_price, 2),
            'time_price': round(time_price, 2),
            'total_price': round(total_price, 2),
            'dynamic_surge': dynamic_surge
        }
        
        serializer = PriceEstimateSerializer(estimate)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=False, methods=['post'])
    def create_with_match(self, request):
        service_type_code = request.data.get('service_type')
        if not service_type_code:
            raise ValidationException(message='请提供服务类型')
        
        order_data = {
            'start_location': request.data.get('start_location'),
            'end_location': request.data.get('end_location'),
            'start_latitude': request.data.get('start_latitude'),
            'start_longitude': request.data.get('start_longitude'),
            'end_latitude': request.data.get('end_latitude'),
            'end_longitude': request.data.get('end_longitude'),
            'estimated_distance': request.data.get('estimated_distance'),
            'estimated_duration': request.data.get('estimated_duration'),
            'estimated_price': request.data.get('estimated_price'),
        }
        
        order = OrderService.create_order(
            user=request.user,
            service_type_code=service_type_code,
            data=order_data
        )
        
        try:
            order = OrderService.match_provider(order.id)
        except BusinessException as e:
            return self.success_response(
                data=ServiceOrderSerializer(order).data,
                message='订单创建成功，正在等待提供者接单'
            )
        
        return self.created_response(
            data=ServiceOrderSerializer(order).data,
            message='订单创建成功，已匹配提供者'
        )

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        reason = request.data.get('reason', '用户取消')
        
        OrderService.cancel_order(
            order_id=pk,
            user=request.user,
            reason=reason
        )
        
        return self.success_response(message='订单已取消')

    @action(detail=True, methods=['post'])
    def accept(self, request, pk=None):
        OrderService.accept_order(
            order_id=pk,
            provider=request.user
        )
        
        return self.success_response(message='接单成功')

    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        OrderService.start_service(
            order_id=pk,
            provider=request.user
        )
        
        return self.success_response(message='服务已开始')

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        rating = request.data.get('rating')
        feedback = request.data.get('feedback', '')
        
        if rating is not None:
            try:
                rating = float(rating)
            except (TypeError, ValueError):
                raise ValidationException(message='评分格式无效')
        
        OrderService.complete_order(
            order_id=pk,
            provider=request.user,
            rating=rating,
            feedback=feedback
        )
        
        return self.success_response(message='服务已完成')

    @action(detail=True, methods=['post'])
    def rate(self, request, pk=None):
        rating = request.data.get('rating')
        feedback = request.data.get('feedback', '')
        
        if rating is None:
            raise ValidationException(message='请提供评分')
        
        try:
            rating = float(rating)
        except (TypeError, ValueError):
            raise ValidationException(message='评分格式无效')
        
        OrderService.rate_order(
            order_id=pk,
            user=request.user,
            rating=rating,
            feedback=feedback
        )
        
        return self.success_response(data={'rating': rating}, message='评价成功')


class ServiceMatchViewSet(BaseViewSet):
    queryset = ServiceMatch.objects.all()
    serializer_class = ServiceMatchSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return ServiceMatch.objects.all()
        return ServiceMatch.objects.filter(provider=user)

    @action(detail=False, methods=['get'])
    def pending_matches(self, request):
        pending = self.get_queryset().filter(
            status='matched',
            expires_at__gte=timezone.now()
        )
        serializer = self.get_serializer(pending, many=True)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=True, methods=['post'])
    def accept_match(self, request, pk=None):
        match = self.get_object()
        
        if match.provider != request.user:
            raise PermissionException(ErrorCode.RESOURCE_ACCESS_DENIED)
        
        if match.status != 'matched':
            raise BusinessException(ErrorCode.ORDER_STATUS_INVALID, '该匹配已过期或已处理')
        
        if match.expires_at < timezone.now():
            match.status = 'expired'
            match.save(update_fields=['status'])
            raise BusinessException(ErrorCode.ORDER_STATUS_INVALID, '匹配已过期')
        
        match.status = 'accepted'
        match.save(update_fields=['status'])
        
        if match.order:
            match.order.provider = request.user
            match.order.status = 'accepted'
            match.order.save(update_fields=['provider', 'status'])
        
        return self.success_response(message='接受匹配成功')

    @action(detail=True, methods=['post'])
    def reject_match(self, request, pk=None):
        match = self.get_object()
        
        if match.provider != request.user:
            raise PermissionException(ErrorCode.RESOURCE_ACCESS_DENIED)
        
        if match.status != 'matched':
            raise BusinessException(ErrorCode.ORDER_STATUS_INVALID, '该匹配已过期或已处理')
        
        match.status = 'rejected'
        match.save(update_fields=['status'])
        
        return self.success_response(message='拒绝匹配成功')


class ProviderAvailabilityViewSet(BaseViewSet):
    queryset = ProviderAvailability.objects.all()
    serializer_class = ProviderAvailabilitySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return ProviderAvailability.objects.all()
        return ProviderAvailability.objects.filter(provider=user)

    @action(detail=False, methods=['get'])
    def nearby_providers(self, request):
        latitude = request.query_params.get('latitude')
        longitude = request.query_params.get('longitude')
        service_type = request.query_params.get('service_type')
        radius = request.query_params.get('radius', 5)
        
        if not latitude or not longitude:
            raise ValidationException(message='请提供经纬度')
        
        try:
            latitude = float(latitude)
            longitude = float(longitude)
            radius = float(radius)
        except (TypeError, ValueError):
            raise ValidationException(message='无效的参数格式')
        
        from users.services import UserService
        
        min_score = 70.0
        if service_type:
            try:
                st = ServiceType.objects.get(code=service_type)
                min_score = st.min_credit_score
            except ServiceType.DoesNotExist:
                pass
        
        nearby = UserService.get_drivers_nearby(
            latitude=latitude,
            longitude=longitude,
            radius_km=radius,
            min_credit_score=min_score
        )
        
        result = []
        for item in nearby:
            profile = item['driver']
            provider_data = {
                'provider_id': profile.user.id,
                'provider_name': profile.user.real_name or profile.user.username,
                'avatar': profile.user.avatar.url if profile.user.avatar else None,
                'service_types': [],
                'distance': round(item['distance'], 2),
                'estimated_arrival': item['estimated_arrival'],
                'average_rating': 4.5,
                'completed_orders': profile.total_trips,
                'credit_score': profile.user.credit_score,
                'current_status': profile.current_status
            }
            result.append(provider_data)
        
        result.sort(key=lambda x: (x['distance'], -x['credit_score']))
        serializer = NearbyProviderSerializer(result[:10], many=True)
        return self.success_response(data=serializer.data, message='获取成功')

    @action(detail=False, methods=['post'])
    def toggle_service(self, request):
        if request.user.user_type not in ['driver', 'service']:
            raise PermissionException(
                ErrorCode.PERMISSION_DENIED,
                '只有服务提供者可以设置服务状态'
            )
        
        service_type_code = request.data.get('service_type')
        if not service_type_code:
            raise ValidationException(message='请提供服务类型')
        
        availability = ServiceTypeService.toggle_availability(
            provider=request.user,
            service_type_code=service_type_code
        )
        
        return self.success_response(
            data={'is_available': availability.is_available},
            message='服务状态更新成功'
        )

    @action(detail=False, methods=['post'])
    def update_status(self, request):
        if request.user.user_type not in ['driver', 'service']:
            raise PermissionException(
                ErrorCode.PERMISSION_DENIED,
                '只有服务提供者可以设置状态'
            )
        
        from users.services import UserService
        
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
    def update_location(self, request):
        if request.user.user_type not in ['driver', 'service']:
            raise PermissionException(
                ErrorCode.PERMISSION_DENIED,
                '只有服务提供者可以更新位置'
            )
        
        from users.services import UserService
        
        latitude = request.data.get('latitude')
        longitude = request.data.get('longitude')
        address = request.data.get('address')
        
        if latitude is None or longitude is None:
            raise ValidationException(message='请提供经纬度')
        
        try:
            latitude = float(latitude)
            longitude = float(longitude)
        except (TypeError, ValueError):
            raise ValidationException(message='无效的坐标格式')
        
        profile = UserService.update_driver_location(
            user=request.user,
            latitude=latitude,
            longitude=longitude,
            location=address
        )
        
        return self.success_response(
            data={'latitude': latitude, 'longitude': longitude},
            message='位置更新成功'
        )
