from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import CreditHistory, DriverProfile

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False)
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'phone', 'password', 'user_type', 
                  'avatar', 'real_name', 'is_verified', 'credit_score', 
                  'total_ratings', 'created_at']
        read_only_fields = ['id', 'is_verified', 'credit_score', 'total_ratings', 'created_at']

    def create(self, validated_data):
        password = validated_data.pop('password', None)
        user = User.objects.create(**validated_data)
        if password:
            user.set_password(password)
            user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class UserRegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True)
    password_confirm = serializers.CharField(write_only=True, required=True)
    
    class Meta:
        model = User
        fields = ['username', 'email', 'phone', 'password', 'password_confirm', 'user_type']

    def validate(self, data):
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError('两次输入的密码不一致')
        if User.objects.filter(phone=data['phone']).exists():
            raise serializers.ValidationError('该手机号已被注册')
        return data

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        user = User.objects.create(**validated_data)
        user.set_password(password)
        user.save()
        return user


class CreditHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = CreditHistory
        fields = ['id', 'rating', 'score_change', 'new_score', 'description', 'created_at']


class DriverProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = DriverProfile
        fields = ['id', 'user', 'license_number', 'license_issue_date', 
                  'license_expiry_date', 'driving_experience_years', 
                  'current_status', 'current_location', 'current_latitude', 
                  'current_longitude', 'total_trips', 'completed_trips', 
                  'average_rating', 'created_at', 'updated_at']
        read_only_fields = ['id', 'total_trips', 'completed_trips', 'average_rating', 'created_at', 'updated_at']
