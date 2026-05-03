from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import VehicleViewSet, MaintenanceRecordViewSet, VehicleSharingViewSet

router = DefaultRouter()
router.register(r'', VehicleViewSet, basename='vehicle')
router.register(r'maintenance', MaintenanceRecordViewSet, basename='maintenance')
router.register(r'sharing', VehicleSharingViewSet, basename='sharing')

urlpatterns = [
    path('', include(router.urls)),
]
