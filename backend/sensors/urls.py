from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    IotDeviceViewSet, SensorDataViewSet, TirePressureViewSet,
    BatteryStatusViewSet, DrivingBehaviorViewSet, VehicleSensorOverviewViewSet
)

router = DefaultRouter()
router.register(r'devices', IotDeviceViewSet, basename='iot-device')
router.register(r'data', SensorDataViewSet, basename='sensor-data')
router.register(r'tire-pressure', TirePressureViewSet, basename='tire-pressure')
router.register(r'battery', BatteryStatusViewSet, basename='battery-status')
router.register(r'driving-behavior', DrivingBehaviorViewSet, basename='driving-behavior')
router.register(r'overview', VehicleSensorOverviewViewSet, basename='sensor-overview')

urlpatterns = [
    path('', include(router.urls)),
]
