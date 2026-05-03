from rest_framework import serializers
from .models import EmergencyContact, EmergencyAlert, RescueDispatch, EmergencyLocationHistory, SOSButton
from users.serializers import UserSerializer
from vehicles.serializers import VehicleSerializer


class EmergencyContactSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    relationship_display = serializers.SerializerMethodField()
    
    class Meta:
        model = EmergencyContact
        fields = ['id', 'user', 'name', 'phone', 'relationship', 'relationship_display',
                  'is_primary', 'notify_on_emergency', 'created_at', 'updated_at']
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']

    def get_relationship_display(self, obj):
        return obj.get_relationship_display()

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        if validated_data.get('is_primary'):
            EmergencyContact.objects.filter(
                user=self.context['request'].user,
                is_primary=True
            ).update(is_primary=False)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        if validated_data.get('is_primary') and not instance.is_primary:
            EmergencyContact.objects.filter(
                user=instance.user,
                is_primary=True
            ).update(is_primary=False)
        return super().update(instance, validated_data)


class EmergencyAlertSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    vehicle = VehicleSerializer(read_only=True)
    acknowledged_by = UserSerializer(read_only=True)
    alert_type_display = serializers.SerializerMethodField()
    severity_display = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    
    class Meta:
        model = EmergencyAlert
        fields = ['id', 'user', 'vehicle', 'alert_type', 'alert_type_display',
                  'severity', 'severity_display', 'status', 'status_display',
                  'latitude', 'longitude', 'location_address', 'location_name',
                  'description', 'additional_info', 'is_manual_trigger',
                  'auto_trigger_reason', 'acknowledged_by', 'acknowledged_at',
                  'resolved_at', 'resolution_notes', 'contacts_notified',
                  'emergency_services_notified', 'created_at', 'updated_at']
        read_only_fields = ['id', 'user', 'acknowledged_by', 'acknowledged_at',
                           'resolved_at', 'created_at', 'updated_at']

    def get_alert_type_display(self, obj):
        return obj.get_alert_type_display()

    def get_severity_display(self, obj):
        return obj.get_severity_display()

    def get_status_display(self, obj):
        return obj.get_status_display()

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class RescueDispatchSerializer(serializers.ModelSerializer):
    alert = EmergencyAlertSerializer(read_only=True)
    dispatcher = UserSerializer(read_only=True)
    status_display = serializers.SerializerMethodField()
    
    class Meta:
        model = RescueDispatch
        fields = ['id', 'alert', 'service_type', 'service_provider', 'contact_phone',
                  'dispatcher', 'assigned_team', 'team_contact',
                  'estimated_arrival_time', 'actual_arrival_time',
                  'status', 'status_display', 'notes', 'created_at', 'updated_at']
        read_only_fields = ['id', 'dispatcher', 'created_at', 'updated_at']

    def get_status_display(self, obj):
        return obj.get_status_display()


class EmergencyLocationHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = EmergencyLocationHistory
        fields = ['id', 'alert', 'latitude', 'longitude', 'location_address',
                  'accuracy', 'timestamp', 'created_at']
        read_only_fields = ['id', 'alert', 'created_at']


class SOSButtonSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    vehicle = VehicleSerializer(read_only=True)
    
    class Meta:
        model = SOSButton
        fields = ['id', 'device_id', 'user', 'vehicle', 'is_active',
                  'last_signal', 'battery_level', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class NearbyEmergencyServiceSerializer(serializers.Serializer):
    service_type = serializers.CharField()
    service_name = serializers.CharField()
    phone = serializers.CharField()
    distance = serializers.FloatField()
    estimated_arrival = serializers.IntegerField()


class AlertOverviewSerializer(serializers.Serializer):
    total_active = serializers.IntegerField()
    by_severity = serializers.DictField()
    by_type = serializers.DictField()
    recent_alerts = EmergencyAlertSerializer(many=True)
