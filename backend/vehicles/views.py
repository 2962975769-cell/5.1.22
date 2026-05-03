from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from .models import Vehicle, MaintenanceRecord, VehicleSharing
from .serializers import (
    VehicleSerializer, MaintenanceRecordSerializer, VehicleSharingSerializer
)


class VehicleViewSet(viewsets.ModelViewSet):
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
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def maintenance_history(self, request, pk=None):
        vehicle = self.get_object()
        records = MaintenanceRecord.objects.filter(vehicle=vehicle).order_by('-service_date')
        serializer = MaintenanceRecordSerializer(records, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        vehicle = self.get_object()
        new_status = request.data.get('status')
        if new_status in dict(Vehicle.STATUS_CHOICES):
            vehicle.status = new_status
            vehicle.save()
            return Response({
                'message': '状态更新成功',
                'status': new_status
            })
        return Response({'error': '无效的状态值'}, status=status.HTTP_400_BAD_REQUEST)


class MaintenanceRecordViewSet(viewsets.ModelViewSet):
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
        from django.utils import timezone
        today = timezone.now().date()
        records = MaintenanceRecord.objects.filter(
            next_service_date__gte=today
        ).order_by('next_service_date')
        serializer = self.get_serializer(records, many=True)
        return Response(serializer.data)


class VehicleSharingViewSet(viewsets.ModelViewSet):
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
        rides = VehicleSharing.objects.filter(
            status='pending',
            sharing_type='carpool'
        ).select_related('vehicle', 'owner')
        serializer = self.get_serializer(rides, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def join_ride(self, request, pk=None):
        ride = self.get_object()
        if ride.status != 'pending':
            return Response({'error': '该行程不可加入'}, status=status.HTTP_400_BAD_REQUEST)
        if ride.owner == request.user:
            return Response({'error': '不能加入自己发布的行程'}, status=status.HTTP_400_BAD_REQUEST)
        
        ride.sharer = request.user
        ride.status = 'confirmed'
        ride.save()
        return Response({
            'message': '成功加入行程',
            'ride': VehicleSharingSerializer(ride).data
        })

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        ride = self.get_object()
        if ride.status not in ['pending', 'confirmed']:
            return Response({'error': '该行程不可取消'}, status=status.HTTP_400_BAD_REQUEST)
        
        ride.status = 'cancelled'
        ride.save()
        return Response({'message': '行程已取消'})

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        ride = self.get_object()
        if ride.status != 'in_progress':
            return Response({'error': '该行程不可完成'}, status=status.HTTP_400_BAD_REQUEST)
        
        ride.status = 'completed'
        ride.save()
        
        rating = request.data.get('rating')
        feedback = request.data.get('feedback')
        if rating:
            ride.rating = rating
            ride.feedback = feedback
            ride.save()
            if ride.owner:
                ride.owner.update_credit_score(rating)
        
        return Response({'message': '行程已完成'})

    @action(detail=True, methods=['post'])
    def rate(self, request, pk=None):
        ride = self.get_object()
        if ride.status != 'completed':
            return Response({'error': '只能对已完成的行程进行评价'}, status=status.HTTP_400_BAD_REQUEST)
        
        rating = request.data.get('rating')
        feedback = request.data.get('feedback')
        
        if not rating or not (0 <= rating <= 5):
            return Response({'error': '请提供有效的评分(0-5)'}, status=status.HTTP_400_BAD_REQUEST)
        
        ride.rating = rating
        ride.feedback = feedback
        ride.save()
        
        if ride.owner:
            ride.owner.update_credit_score(rating)
        
        return Response({
            'message': '评价成功',
            'rating': rating,
            'feedback': feedback
        })
