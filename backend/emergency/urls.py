from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    EmergencyContactViewSet, EmergencyAlertViewSet, RescueDispatchViewSet,
    EmergencyLocationHistoryViewSet, SOSButtonViewSet
)

router = DefaultRouter()
router.register(r'contacts', EmergencyContactViewSet, basename='emergency-contact')
router.register(r'alerts', EmergencyAlertViewSet, basename='emergency-alert')
router.register(r'dispatches', RescueDispatchViewSet, basename='rescue-dispatch')
router.register(r'locations', EmergencyLocationHistoryViewSet, basename='location-history')
router.register(r'sos-buttons', SOSButtonViewSet, basename='sos-button')

urlpatterns = [
    path('', include(router.urls)),
]
