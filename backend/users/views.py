from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.contrib.auth import get_user_model
from .models import CreditHistory, DriverProfile
from .serializers import (
    UserSerializer, UserRegisterSerializer, 
    CreditHistorySerializer, DriverProfileSerializer
)

User = get_user_model()


class UserViewSet(viewsets.ModelViewSet):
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

    @action(detail=False, methods=['post'], permission_classes=[permissions.AllowAny])
    def register(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response({
            'message': '注册成功',
            'user': UserSerializer(user).data
        }, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'])
    def me(self, request):
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def credit_history(self, request, pk=None):
        user = self.get_object()
        history = CreditHistory.objects.filter(user=user).order_by('-created_at')
        serializer = CreditHistorySerializer(history, many=True)
        return Response(serializer.data)


class DriverProfileViewSet(viewsets.ModelViewSet):
    queryset = DriverProfile.objects.all()
    serializer_class = DriverProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if self.request.user.user_type == 'admin':
            return DriverProfile.objects.all()
        return DriverProfile.objects.filter(user=self.request.user)

    @action(detail=False, methods=['get'])
    def available_drivers(self, request):
        drivers = DriverProfile.objects.filter(
            current_status='available',
            user__credit_score__gte=70
        ).order_by('-user__credit_score')
        serializer = self.get_serializer(drivers, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        profile = self.get_object()
        new_status = request.data.get('status')
        if new_status in ['available', 'busy', 'offline']:
            profile.current_status = new_status
            profile.save()
            return Response({
                'message': '状态更新成功',
                'status': new_status
            })
        return Response({'error': '无效的状态值'}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def update_location(self, request, pk=None):
        profile = self.get_object()
        latitude = request.data.get('latitude')
        longitude = request.data.get('longitude')
        location = request.data.get('location', '')
        
        if latitude and longitude:
            profile.current_latitude = latitude
            profile.current_longitude = longitude
            profile.current_location = location
            profile.save()
            return Response({
                'message': '位置更新成功',
                'latitude': latitude,
                'longitude': longitude
            })
        return Response({'error': '无效的位置信息'}, status=status.HTTP_400_BAD_REQUEST)
