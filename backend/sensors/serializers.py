from rest_framework import serializers
from .models import IotDevice, SensorData, TirePressure, BatteryStatus, DrivingBehavior
from vehicles.serializers import VehicleSerializer
from users.serializers import UserSerializer


class IotDeviceSerializer(serializers.ModelSerializer):
    vehicle = VehicleSerializer(read_only=True)
    vehicle_id = serializers.PrimaryKeyRelatedField(
        queryset='vehicles.models.Vehicle',
        source='vehicle',
        write_only=True
    )
    
    class Meta:
        model = IotDevice
        fields = ['id', 'vehicle', 'vehicle_id', 'device_id', 'device_type', 
                  'manufacturer', 'model', 'firmware_version', 'status', 
                  'last_heartbeat', 'installation_date', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class SensorDataSerializer(serializers.ModelSerializer):
    vehicle = VehicleSerializer(read_only=True)
    device = IotDeviceSerializer(read_only=True)
    
    class Meta:
        model = SensorData
        fields = ['id', 'vehicle', 'device', 'timestamp', 'latitude', 'longitude',
                  'speed', 'rpm', 'coolant_temp', 'fuel_level', 'battery_voltage',
                  'engine_load', 'throttle_position', 'intake_air_temp', 'mass_air_flow',
                  'ambient_temp', 'barometric_pressure', 'created_at']
        read_only_fields = ['id', 'created_at']


class TirePressureSerializer(serializers.ModelSerializer):
    vehicle = VehicleSerializer(read_only=True)
    
    class Meta:
        model = TirePressure
        fields = ['id', 'vehicle', 'wheel_position', 'pressure', 'temperature',
                  'is_normal', 'warning_level', 'timestamp', 'created_at']
        read_only_fields = ['id', 'created_at']


class BatteryStatusSerializer(serializers.ModelSerializer):
    vehicle = VehicleSerializer(read_only=True)
    
    class Meta:
        model = BatteryStatus
        fields = ['id', 'vehicle', 'voltage', 'current', 'state_of_charge',
                  'state_of_health', 'health_status', 'temperature', 'cycle_count',
                  'remaining_capacity', 'full_capacity', 'is_charging', 'timestamp', 'created_at']
        read_only_fields = ['id', 'created_at']


class DrivingBehaviorSerializer(serializers.ModelSerializer):
    vehicle = VehicleSerializer(read_only=True)
    driver = UserSerializer(read_only=True)
    
    class Meta:
        model = DrivingBehavior
        fields = ['id', 'vehicle', 'driver', 'behavior_type', 'severity',
                  'timestamp', 'latitude', 'longitude', 'location', 
                  'speed_at_time', 'acceleration', 'impact_score', 'notes', 'created_at']
        read_only_fields = ['id', 'created_at']


class VehicleSensorOverviewSerializer(serializers.Serializer):
    vehicle_id = serializers.IntegerField()
    plate_number = serializers.CharField()
    last_update = serializers.DateTimeField()
    
    battery = serializers.DictField()
    tire_pressures = serializers.ListField(child=serializers.DictField())
    fuel_level = serializers.FloatField(allow_null=True)
    current_speed = serializers.FloatField(allow_null=True)
    coolant_temp = serializers.FloatField(allow_null=True)
    
    alerts = serializers.ListField(child=serializers.DictField())
