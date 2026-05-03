from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from django.utils import timezone
from datetime import timedelta
import random
from .models import ServiceType, ServiceOrder, ServiceMatch, ProviderAvailability
from .serializers import (
    ServiceTypeSerializer, ServiceOrderSerializer, ServiceMatchSerializer,
    ProviderAvailabilitySerializer, NearbyProviderSerializer, PriceEstimateSerializer
)


class ServiceTypeViewSet(viewsets.ModelViewSet):
    queryset = ServiceType.objects.all()
    serializer_class = ServiceTypeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ServiceType.objects.filter(is_active=True)


class ServiceOrderViewSet(viewsets.ModelViewSet):
    queryset = ServiceOrder.objects.all()
    serializer_class = ServiceOrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return ServiceOrder.objects.all()
        return ServiceOrder.objects.filter(Q(customer=user) | Q(provider=user))

    @action(detail=False, methods=['get'])
    def my_orders(self, request):
        user = request.user
        status_filter = request.query_params.get('status')
        role = request.query_params.get('role')
        
        queryset = self.get_queryset()
        
        if role == 'customer':
            queryset = queryset.filter(customer=user)
        elif role == 'provider':
            queryset = queryset.filter(provider=user)
        
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def active_orders(self, request):
        user = request.user
        active_statuses = ['pending', 'accepted', 'arrived', 'in_progress']
        queryset = self.get_queryset().filter(status__in=active_statuses)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def estimate_price(self, request):
        service_type_code = request.data.get('service_type')
        distance = float(request.data.get('distance', 0))
        duration = int(request.data.get('duration', 0))
        
        if not service_type_code:
            return Response({'error': '请提供服务类型'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            service_type = ServiceType.objects.get(code=service_type_code)
        except ServiceType.DoesNotExist:
            return Response({'error': '服务类型不存在'}, status=status.HTTP_404_NOT_FOUND)
        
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
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        order = self.get_object()
        
        if order.status not in ['pending', 'accepted']:
            return Response({'error': '该订单不可取消'}, status=status.HTTP_400_BAD_REQUEST)
        
        if order.customer != request.user and request.user.user_type != 'admin':
            return Response({'error': '无权限取消该订单'}, status=status.HTTP_403_FORBIDDEN)
        
        order.status = 'cancelled'
        order.cancel_reason = request.data.get('reason', '用户取消')
        order.save()
        
        return Response({'message': '订单已取消', 'order_id': order.id})

    @action(detail=True, methods=['post'])
    def accept(self, request, pk=None):
        order = self.get_object()
        
        if order.status != 'pending':
            return Response({'error': '该订单不可接单'}, status=status.HTTP_400_BAD_REQUEST)
        
        if request.user.user_type not in ['driver', 'service']:
            return Response({'error': '只有服务提供者可以接单'}, status=status.HTTP_403_FORBIDDEN)
        
        if order.service_type.min_credit_score > request.user.credit_score:
            return Response({
                'error': f'信用分不足，需要至少{order.service_type.min_credit_score}分'
            }, status=status.HTTP_403_FORBIDDEN)
        
        order.provider = request.user
        order.status = 'accepted'
        order.save()
        
        return Response({'message': '接单成功', 'order_id': order.id})

    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        order = self.get_object()
        
        if order.status != 'arrived':
            return Response({'error': '请先到达出发地'}, status=status.HTTP_400_BAD_REQUEST)
        
        if order.provider != request.user:
            return Response({'error': '无权限操作该订单'}, status=status.HTTP_403_FORBIDDEN)
        
        order.status = 'in_progress'
        order.actual_start_time = timezone.now()
        order.save()
        
        return Response({'message': '服务开始', 'start_time': order.actual_start_time})

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        order = self.get_object()
        
        if order.status != 'in_progress':
            return Response({'error': '该订单不可完成'}, status=status.HTTP_400_BAD_REQUEST)
        
        if order.provider != request.user:
            return Response({'error': '无权限操作该订单'}, status=status.HTTP_403_FORBIDDEN)
        
        order.status = 'completed'
        order.actual_end_time = timezone.now()
        if order.actual_start_time:
            order.actual_duration = int(
                (order.actual_end_time - order.actual_start_time).total_seconds() / 60
            )
        order.actual_price = order.estimated_price
        order.save()
        
        return Response({'message': '服务完成', 'end_time': order.actual_end_time})

    @action(detail=True, methods=['post'])
    def rate(self, request, pk=None):
        order = self.get_object()
        
        if order.status != 'completed':
            return Response({'error': '只能对已完成的订单评价'}, status=status.HTTP_400_BAD_REQUEST)
        
        rating = float(request.data.get('rating'))
        feedback = request.data.get('feedback', '')
        is_customer = request.user == order.customer
        
        if not (0 <= rating <= 5):
            return Response({'error': '评分必须在0-5之间'}, status=status.HTTP_400_BAD_REQUEST)
        
        if is_customer:
            order.customer_rating = rating
            order.customer_feedback = feedback
            if order.provider:
                order.provider.update_credit_score(rating)
        else:
            order.provider_rating = rating
            order.provider_feedback = feedback
        
        order.save()
        
        return Response({'message': '评价成功', 'rating': rating})


class ServiceMatchViewSet(viewsets.ModelViewSet):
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
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def accept_match(self, request, pk=None):
        match = self.get_object()
        
        if match.status != 'matched':
            return Response({'error': '该匹配已过期或已处理'}, status=status.HTTP_400_BAD_REQUEST)
        
        if match.provider != request.user:
            return Response({'error': '无权限操作该匹配'}, status=status.HTTP_403_FORBIDDEN)
        
        if match.expires_at < timezone.now():
            match.status = 'expired'
            match.save()
            return Response({'error': '匹配已过期'}, status=status.HTTP_400_BAD_REQUEST)
        
        match.status = 'accepted'
        match.save()
        
        match.order.provider = request.user
        match.order.status = 'accepted'
        match.order.save()
        
        return Response({'message': '接受匹配成功', 'match_id': match.id})

    @action(detail=True, methods=['post'])
    def reject_match(self, request, pk=None):
        match = self.get_object()
        
        if match.status != 'matched':
            return Response({'error': '该匹配已过期或已处理'}, status=status.HTTP_400_BAD_REQUEST)
        
        if match.provider != request.user:
            return Response({'error': '无权限操作该匹配'}, status=status.HTTP_403_FORBIDDEN)
        
        match.status = 'rejected'
        match.save()
        
        return Response({'message': '拒绝匹配成功'})


class ProviderAvailabilityViewSet(viewsets.ModelViewSet):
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
        radius = float(request.query_params.get('radius', 5))
        
        if not latitude or not longitude:
            return Response({'error': '请提供经纬度'}, status=status.HTTP_400_BAD_REQUEST)
        
        latitude = float(latitude)
        longitude = float(longitude)
        
        queryset = ProviderAvailability.objects.filter(
            current_status='available'
        ).select_related('provider')
        
        if service_type:
            queryset = queryset.filter(service_types__code=service_type)
        
        providers = []
        for pa in queryset:
            if pa.current_latitude and pa.current_longitude:
                from geopy.distance import geodesic
                distance = geodesic(
                    (latitude, longitude),
                    (pa.current_latitude, pa.current_longitude)
                ).km
                
                if distance <= radius:
                    estimated_arrival = int(distance * 3)
                    
                    providers.append({
                        'provider_id': pa.provider.id,
                        'provider_name': pa.provider.real_name or pa.provider.username,
                        'avatar': pa.provider.avatar.url if pa.provider.avatar else None,
                        'service_types': [st.name for st in pa.service_types.all()],
                        'distance': round(distance, 2),
                        'estimated_arrival': estimated_arrival,
                        'average_rating': pa.average_rating,
                        'completed_orders': pa.completed_orders,
                        'credit_score': pa.provider.credit_score,
                        'current_status': pa.current_status
                    })
        
        providers.sort(key=lambda x: (x['distance'], -x['credit_score']))
        serializer = NearbyProviderSerializer(providers[:10], many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def update_status(self, request):
        user = request.user
        
        if user.user_type not in ['driver', 'service']:
            return Response({'error': '只有服务提供者可以设置状态'}, status=status.HTTP_403_FORBIDDEN)
        
        try:
            availability = ProviderAvailability.objects.get(provider=user)
        except ProviderAvailability.DoesNotExist:
            availability = ProviderAvailability.objects.create(provider=user)
        
        new_status = request.data.get('status')
        if new_status not in ['available', 'busy', 'offline', 'break']:
            return Response({'error': '无效的状态'}, status=status.HTTP_400_BAD_REQUEST)
        
        availability.current_status = new_status
        if new_status != 'offline':
            availability.last_online = timezone.now()
        availability.save()
        
        return Response({
            'message': '状态更新成功',
            'status': new_status,
            'status_display': availability.get_current_status_display()
        })

    @action(detail=False, methods=['post'])
    def update_location(self, request):
        user = request.user
        
        if user.user_type not in ['driver', 'service']:
            return Response({'error': '只有服务提供者可以更新位置'}, status=status.HTTP_403_FORBIDDEN)
        
        try:
            availability = ProviderAvailability.objects.get(provider=user)
        except ProviderAvailability.DoesNotExist:
            availability = ProviderAvailability.objects.create(provider=user)
        
        latitude = request.data.get('latitude')
        longitude = request.data.get('longitude')
        address = request.data.get('address', '')
        
        if latitude is None or longitude is None:
            return Response({'error': '请提供经纬度'}, status=status.HTTP_400_BAD_REQUEST)
        
        availability.current_latitude = float(latitude)
        availability.current_longitude = float(longitude)
        availability.current_address = address
        availability.save()
        
        return Response({
            'message': '位置更新成功',
            'latitude': latitude,
            'longitude': longitude
        })
