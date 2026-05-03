from rest_framework import serializers
from .models import ServiceType, ServiceOrder, ServiceMatch, ProviderAvailability
from vehicles.serializers import VehicleSerializer
from users.serializers import UserSerializer


class ServiceTypeSerializer(serializers.ModelSerializer):
    code_display = serializers.SerializerMethodField()
    
    class Meta:
        model = ServiceType
        fields = ['id', 'name', 'code', 'code_display', 'description',
                  'base_price', 'price_per_km', 'price_per_minute',
                  'is_active', 'min_credit_score', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_code_display(self, obj):
        return obj.get_code_display()


class ServiceOrderSerializer(serializers.ModelSerializer):
    service_type = ServiceTypeSerializer(read_only=True)
    service_type_id = serializers.PrimaryKeyRelatedField(
        queryset=ServiceType.objects.all(),
        source='service_type',
        write_only=True
    )
    customer = UserSerializer(read_only=True)
    provider = UserSerializer(read_only=True)
    provider_id = serializers.PrimaryKeyRelatedField(
        queryset='users.models.User',
        source='provider',
        write_only=True,
        required=False,
        allow_null=True
    )
    vehicle = VehicleSerializer(read_only=True)
    vehicle_id = serializers.PrimaryKeyRelatedField(
        queryset='vehicles.models.Vehicle',
        source='vehicle',
        write_only=True,
        required=False,
        allow_null=True
    )
    status_display = serializers.SerializerMethodField()
    payment_status_display = serializers.SerializerMethodField()
    
    class Meta:
        model = ServiceOrder
        fields = ['id', 'service_type', 'service_type_id', 'customer', 'provider', 
                  'provider_id', 'vehicle', 'vehicle_id',
                  'start_location', 'start_latitude', 'start_longitude',
                  'end_location', 'end_latitude', 'end_longitude',
                  'scheduled_time', 'actual_start_time', 'actual_end_time',
                  'estimated_distance', 'actual_distance',
                  'estimated_duration', 'actual_duration',
                  'estimated_price', 'actual_price',
                  'status', 'status_display', 'payment_status', 'payment_status_display',
                  'customer_rating', 'customer_feedback',
                  'provider_rating', 'provider_feedback',
                  'notes', 'cancel_reason',
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'customer', 'created_at', 'updated_at']

    def get_status_display(self, obj):
        return obj.get_status_display()

    def get_payment_status_display(self, obj):
        return obj.get_payment_status_display()

    def create(self, validated_data):
        validated_data['customer'] = self.context['request'].user
        return super().create(validated_data)


class ServiceMatchSerializer(serializers.ModelSerializer):
    order = ServiceOrderSerializer(read_only=True)
    provider = UserSerializer(read_only=True)
    status_display = serializers.SerializerMethodField()
    
    class Meta:
        model = ServiceMatch
        fields = ['id', 'order', 'provider', 'match_score', 
                  'distance_from_order', 'estimated_arrival_time',
                  'status', 'status_display', 'expires_at',
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_status_display(self, obj):
        return obj.get_status_display()


class ProviderAvailabilitySerializer(serializers.ModelSerializer):
    provider = UserSerializer(read_only=True)
    service_types = ServiceTypeSerializer(many=True, read_only=True)
    vehicle = VehicleSerializer(read_only=True)
    current_status_display = serializers.SerializerMethodField()
    
    class Meta:
        model = ProviderAvailability
        fields = ['id', 'provider', 'current_status', 'current_status_display',
                  'service_types', 'current_latitude', 'current_longitude',
                  'current_address', 'vehicle', 'total_orders', 'completed_orders',
                  'cancelled_orders', 'average_rating', 'last_online',
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'provider', 'total_orders', 'completed_orders',
                           'cancelled_orders', 'average_rating', 'last_online',
                           'created_at', 'updated_at']

    def get_current_status_display(self, obj):
        return obj.get_current_status_display()


class NearbyProviderSerializer(serializers.Serializer):
    provider_id = serializers.IntegerField()
    provider_name = serializers.CharField()
    avatar = serializers.CharField(allow_null=True)
    service_types = serializers.ListField(child=serializers.CharField())
    distance = serializers.FloatField()
    estimated_arrival = serializers.IntegerField()
    average_rating = serializers.FloatField()
    completed_orders = serializers.IntegerField()
    credit_score = serializers.FloatField()
    current_status = serializers.CharField()


class PriceEstimateSerializer(serializers.Serializer):
    service_type = serializers.CharField()
    service_type_name = serializers.CharField()
    estimated_distance = serializers.FloatField()
    estimated_duration = serializers.IntegerField()
    base_price = serializers.DecimalField(max_digits=10, decimal_places=2)
    distance_price = serializers.DecimalField(max_digits=10, decimal_places=2)
    time_price = serializers.DecimalField(max_digits=10, decimal_places=2)
    total_price = serializers.DecimalField(max_digits=10, decimal_places=2)
    dynamic_surge = serializers.FloatField(default=1.0)
