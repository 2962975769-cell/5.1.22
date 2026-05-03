from rest_framework import serializers
from .models import Vehicle, MaintenanceRecord, VehicleSharing
from users.serializers import UserSerializer


class VehicleSerializer(serializers.ModelSerializer):
    owner = UserSerializer(read_only=True)
    
    class Meta:
        model = Vehicle
        fields = ['id', 'owner', 'plate_number', 'vin', 'brand', 'model', 
                  'year', 'color', 'fuel_type', 'transmission', 'mileage', 
                  'seating_capacity', 'vehicle_photo', 'registration_date', 
                  'insurance_expiry', 'inspection_expiry', 'status', 
                  'is_smart_vehicle', 'iot_device_id', 'created_at', 'updated_at']
        read_only_fields = ['id', 'owner', 'created_at', 'updated_at']


class MaintenanceRecordSerializer(serializers.ModelSerializer):
    vehicle = VehicleSerializer(read_only=True)
    vehicle_id = serializers.PrimaryKeyRelatedField(
        queryset=Vehicle.objects.all(), 
        source='vehicle', 
        write_only=True
    )
    
    class Meta:
        model = MaintenanceRecord
        fields = ['id', 'vehicle', 'vehicle_id', 'maintenance_type', 
                  'service_provider', 'service_date', 'mileage_at_service', 
                  'description', 'cost', 'next_service_date', 'next_service_mileage',
                  'invoice_photo', 'notes', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class VehicleSharingSerializer(serializers.ModelSerializer):
    vehicle = VehicleSerializer(read_only=True)
    vehicle_id = serializers.PrimaryKeyRelatedField(
        queryset=Vehicle.objects.all(), 
        source='vehicle', 
        write_only=True
    )
    owner = UserSerializer(read_only=True)
    sharer = UserSerializer(read_only=True)
    sharer_id = serializers.PrimaryKeyRelatedField(
        queryset='users.models.User',
        source='sharer',
        write_only=True,
        required=False,
        allow_null=True
    )
    
    class Meta:
        model = VehicleSharing
        fields = ['id', 'vehicle', 'vehicle_id', 'owner', 'sharer', 'sharer_id',
                  'sharing_type', 'start_location', 'end_location', 
                  'start_latitude', 'start_longitude', 'end_latitude', 'end_longitude',
                  'start_time', 'end_time', 'estimated_distance', 'estimated_duration',
                  'price', 'status', 'rating', 'feedback', 'created_at', 'updated_at']
        read_only_fields = ['id', 'owner', 'created_at', 'updated_at']

    def create(self, validated_data):
        validated_data['owner'] = self.context['request'].user
        return super().create(validated_data)
