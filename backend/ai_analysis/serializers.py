from rest_framework import serializers
from .models import DrivingSafetyScore, EnergySavingSuggestion, DrivingPattern, AIReport
from vehicles.serializers import VehicleSerializer
from users.serializers import UserSerializer


class DrivingSafetyScoreSerializer(serializers.ModelSerializer):
    vehicle = VehicleSerializer(read_only=True)
    driver = UserSerializer(read_only=True)
    level_display = serializers.SerializerMethodField()
    
    class Meta:
        model = DrivingSafetyScore
        fields = ['id', 'vehicle', 'driver', 'score', 'level', 'level_display',
                  'rapid_acceleration_count', 'rapid_deceleration_count', 
                  'sharp_turn_count', 'over_speed_count', 'fatigue_driving_count',
                  'average_speed', 'max_speed', 'total_distance', 'driving_duration',
                  'period_start', 'period_end', 'created_at']
        read_only_fields = ['id', 'created_at']

    def get_level_display(self, obj):
        return obj.get_level_display()


class EnergySavingSuggestionSerializer(serializers.ModelSerializer):
    vehicle = VehicleSerializer(read_only=True)
    driver = UserSerializer(read_only=True)
    category_display = serializers.SerializerMethodField()
    priority_display = serializers.SerializerMethodField()
    
    class Meta:
        model = EnergySavingSuggestion
        fields = ['id', 'vehicle', 'driver', 'category', 'category_display',
                  'priority', 'priority_display', 'title', 'description',
                  'expected_saving_percent', 'fuel_efficiency_score', 'related_data',
                  'is_applied', 'applied_at', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_category_display(self, obj):
        return obj.get_category_display()

    def get_priority_display(self, obj):
        return obj.get_priority_display()


class DrivingPatternSerializer(serializers.ModelSerializer):
    vehicle = VehicleSerializer(read_only=True)
    driver = UserSerializer(read_only=True)
    pattern_type_display = serializers.SerializerMethodField()
    fuel_efficiency_rating_display = serializers.SerializerMethodField()
    
    class Meta:
        model = DrivingPattern
        fields = ['id', 'vehicle', 'driver', 'pattern_type', 'pattern_type_display',
                  'confidence', 'avg_acceleration', 'avg_deceleration', 
                  'avg_speed_variance', 'idle_time_ratio', 'fuel_efficiency_rating',
                  'fuel_efficiency_rating_display', 'analysis_period_days', 
                  'sample_count', 'created_at']
        read_only_fields = ['id', 'created_at']

    def get_pattern_type_display(self, obj):
        return obj.get_pattern_type_display()

    def get_fuel_efficiency_rating_display(self, obj):
        return obj.get_fuel_efficiency_rating_display() if obj.fuel_efficiency_rating else None


class AIReportSerializer(serializers.ModelSerializer):
    vehicle = VehicleSerializer(read_only=True)
    driver = UserSerializer(read_only=True)
    report_type_display = serializers.SerializerMethodField()
    overall_rating_display = serializers.SerializerMethodField()
    
    class Meta:
        model = AIReport
        fields = ['id', 'vehicle', 'driver', 'report_type', 'report_type_display',
                  'safety_score_summary', 'energy_analysis', 'maintenance_recommendations',
                  'driving_pattern_summary', 'overall_rating', 'overall_rating_display',
                  'period_start', 'period_end', 'generated_at']
        read_only_fields = ['id', 'generated_at']

    def get_report_type_display(self, obj):
        return obj.get_report_type_display()

    def get_overall_rating_display(self, obj):
        return obj.get_overall_rating_display() if obj.overall_rating else None


class SafetyScoreTrendSerializer(serializers.Serializer):
    date = serializers.DateField()
    score = serializers.FloatField()
    level = serializers.CharField()


class DriverRankingSerializer(serializers.Serializer):
    driver_id = serializers.IntegerField()
    driver_name = serializers.CharField()
    avg_score = serializers.FloatField()
    total_trips = serializers.IntegerField()
    rank = serializers.IntegerField()
