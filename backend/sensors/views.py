from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Avg, Max, Min
from django.utils import timezone
from datetime import timedelta
from .models import IotDevice, SensorData, TirePressure, BatteryStatus, DrivingBehavior
from .serializers import (
    IotDeviceSerializer, SensorDataSerializer, TirePressureSerializer,
    BatteryStatusSerializer, DrivingBehaviorSerializer, VehicleSensorOverviewSerializer
)
from vehicles.models import Vehicle


class IotDeviceViewSet(viewsets.ModelViewSet):
    queryset = IotDevice.objects.all()
    serializer_class = IotDeviceSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return IotDevice.objects.all()
        return IotDevice.objects.filter(vehicle__owner=user)

    @action(detail=True, methods=['post'])
    def heartbeat(self, request, pk=None):
        device = self.get_object()
        device.last_heartbeat = timezone.now()
        device.status = 'active'
        device.save()
        return Response({'message': '心跳更新成功'})


class SensorDataViewSet(viewsets.ModelViewSet):
    queryset = SensorData.objects.all()
    serializer_class = SensorDataSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return SensorData.objects.all()
        return SensorData.objects.filter(vehicle__owner=user)

    @action(detail=False, methods=['get'])
    def vehicle_latest(self, request):
        vehicle_id = request.query_params.get('vehicle_id')
        if not vehicle_id:
            return Response({'error': '请提供vehicle_id'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            vehicle = Vehicle.objects.get(id=vehicle_id)
        except Vehicle.DoesNotExist:
            return Response({'error': '车辆不存在'}, status=status.HTTP_404_NOT_FOUND)
        
        latest_data = SensorData.objects.filter(vehicle=vehicle).first()
        if latest_data:
            serializer = self.get_serializer(latest_data)
            return Response(serializer.data)
        return Response({'message': '暂无传感器数据'})

    @action(detail=False, methods=['get'])
    def vehicle_history(self, request):
        vehicle_id = request.query_params.get('vehicle_id')
        hours = int(request.query_params.get('hours', 24))
        
        if not vehicle_id:
            return Response({'error': '请提供vehicle_id'}, status=status.HTTP_400_BAD_REQUEST)
        
        time_threshold = timezone.now() - timedelta(hours=hours)
        data = SensorData.objects.filter(
            vehicle_id=vehicle_id,
            timestamp__gte=time_threshold
        ).order_by('timestamp')
        
        serializer = self.get_serializer(data, many=True)
        return Response(serializer.data)


class TirePressureViewSet(viewsets.ModelViewSet):
    queryset = TirePressure.objects.all()
    serializer_class = TirePressureSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return TirePressure.objects.all()
        return TirePressure.objects.filter(vehicle__owner=user)

    @action(detail=False, methods=['get'])
    def vehicle_latest(self, request):
        vehicle_id = request.query_params.get('vehicle_id')
        if not vehicle_id:
            return Response({'error': '请提供vehicle_id'}, status=status.HTTP_400_BAD_REQUEST)
        
        latest_pressures = {}
        for position in ['fl', 'fr', 'rl', 'rr']:
            pressure = TirePressure.objects.filter(
                vehicle_id=vehicle_id,
                wheel_position=position
            ).first()
            if pressure:
                latest_pressures[position] = TirePressureSerializer(pressure).data
        
        return Response(latest_pressures)

    @action(detail=False, methods=['get'])
    def alerts(self, request):
        user = self.request.user
        if user.user_type == 'admin':
            queryset = TirePressure.objects.filter(is_normal=False)
        else:
            queryset = TirePressure.objects.filter(
                vehicle__owner=user,
                is_normal=False
            )
        
        alerts = []
        vehicle_ids = set(queryset.values_list('vehicle_id', flat=True))
        
        for vehicle_id in vehicle_ids:
            vehicle = Vehicle.objects.get(id=vehicle_id)
            latest_alerts = queryset.filter(vehicle_id=vehicle_id)[:4]
            alerts.append({
                'vehicle_id': vehicle.id,
                'plate_number': vehicle.plate_number,
                'alerts': TirePressureSerializer(latest_alerts, many=True).data
            })
        
        return Response(alerts)


class BatteryStatusViewSet(viewsets.ModelViewSet):
    queryset = BatteryStatus.objects.all()
    serializer_class = BatteryStatusSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return BatteryStatus.objects.all()
        return BatteryStatus.objects.filter(vehicle__owner=user)

    @action(detail=False, methods=['get'])
    def vehicle_latest(self, request):
        vehicle_id = request.query_params.get('vehicle_id')
        if not vehicle_id:
            return Response({'error': '请提供vehicle_id'}, status=status.HTTP_400_BAD_REQUEST)
        
        latest = BatteryStatus.objects.filter(vehicle_id=vehicle_id).first()
        if latest:
            serializer = self.get_serializer(latest)
            return Response(serializer.data)
        return Response({'message': '暂无电池数据'})

    @action(detail=False, methods=['get'])
    def vehicle_stats(self, request):
        vehicle_id = request.query_params.get('vehicle_id')
        days = int(request.query_params.get('days', 7))
        
        if not vehicle_id:
            return Response({'error': '请提供vehicle_id'}, status=status.HTTP_400_BAD_REQUEST)
        
        time_threshold = timezone.now() - timedelta(days=days)
        data = BatteryStatus.objects.filter(
            vehicle_id=vehicle_id,
            timestamp__gte=time_threshold
        )
        
        stats = {
            'avg_soc': data.aggregate(Avg('state_of_charge'))['state_of_charge__avg'],
            'min_soc': data.aggregate(Min('state_of_charge'))['state_of_charge__min'],
            'max_soc': data.aggregate(Max('state_of_charge'))['state_of_charge__max'],
            'avg_voltage': data.aggregate(Avg('voltage'))['voltage__avg'],
            'health_status': data.first().health_status if data.first() else None,
            'data_count': data.count()
        }
        
        return Response(stats)


class DrivingBehaviorViewSet(viewsets.ModelViewSet):
    queryset = DrivingBehavior.objects.all()
    serializer_class = DrivingBehaviorSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return DrivingBehavior.objects.all()
        return DrivingBehavior.objects.filter(vehicle__owner=user) | DrivingBehavior.objects.filter(driver=user)

    @action(detail=False, methods=['get'])
    def vehicle_history(self, request):
        vehicle_id = request.query_params.get('vehicle_id')
        days = int(request.query_params.get('days', 30))
        
        if not vehicle_id:
            return Response({'error': '请提供vehicle_id'}, status=status.HTTP_400_BAD_REQUEST)
        
        time_threshold = timezone.now() - timedelta(days=days)
        behaviors = DrivingBehavior.objects.filter(
            vehicle_id=vehicle_id,
            timestamp__gte=time_threshold
        )
        
        summary = {
            'total_events': behaviors.count(),
            'by_type': {},
            'by_severity': {},
            'events': DrivingBehaviorSerializer(behaviors, many=True).data
        }
        
        for behavior in behaviors:
            behavior_type = behavior.behavior_type
            if behavior_type not in summary['by_type']:
                summary['by_type'][behavior_type] = 0
            summary['by_type'][behavior_type] += 1
            
            severity = behavior.severity
            if severity not in summary['by_severity']:
                summary['by_severity'][severity] = 0
            summary['by_severity'][severity] += 1
        
        return Response(summary)


class VehicleSensorOverviewViewSet(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=False, methods=['get'])
    def overview(self, request):
        user = request.user
        if user.user_type == 'admin':
            vehicles = Vehicle.objects.filter(is_smart_vehicle=True)
        else:
            vehicles = Vehicle.objects.filter(owner=user, is_smart_vehicle=True)
        
        overviews = []
        for vehicle in vehicles:
            overview = self._get_vehicle_overview(vehicle)
            overviews.append(overview)
        
        return Response(overviews)

    @action(detail=True, methods=['get'])
    def vehicle_overview(self, request, pk=None):
        try:
            vehicle = Vehicle.objects.get(id=pk)
        except Vehicle.DoesNotExist:
            return Response({'error': '车辆不存在'}, status=status.HTTP_404_NOT_FOUND)
        
        overview = self._get_vehicle_overview(vehicle)
        return Response(overview)

    def _get_vehicle_overview(self, vehicle):
        latest_sensor = SensorData.objects.filter(vehicle=vehicle).first()
        latest_battery = BatteryStatus.objects.filter(vehicle=vehicle).first()
        
        tire_pressures = []
        for position in ['fl', 'fr', 'rl', 'rr']:
            pressure = TirePressure.objects.filter(vehicle=vehicle, wheel_position=position).first()
            if pressure:
                tire_pressures.append({
                    'position': position,
                    'pressure': pressure.pressure,
                    'temperature': pressure.temperature,
                    'is_normal': pressure.is_normal,
                    'warning_level': pressure.warning_level
                })
        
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
        
        for tp in tire_pressures:
            if not tp['is_normal']:
                alerts.append({
                    'type': 'tire_pressure',
                    'level': tp['warning_level'],
                    'position': tp['position'],
                    'message': f'{tp["position"]}胎压异常: {tp["pressure"]}bar'
                })
        
        return {
            'vehicle_id': vehicle.id,
            'plate_number': vehicle.plate_number,
            'brand': vehicle.brand,
            'model': vehicle.model,
            'last_update': latest_sensor.timestamp if latest_sensor else None,
            
            'battery': {
                'state_of_charge': latest_battery.state_of_charge if latest_battery else None,
                'voltage': latest_battery.voltage if latest_battery else None,
                'health_status': latest_battery.health_status if latest_battery else None,
                'is_charging': latest_battery.is_charging if latest_battery else None
            },
            
            'tire_pressures': tire_pressures,
            'fuel_level': latest_sensor.fuel_level if latest_sensor else None,
            'current_speed': latest_sensor.speed if latest_sensor else None,
            'coolant_temp': latest_sensor.coolant_temp if latest_sensor else None,
            
            'alerts': alerts
        }
