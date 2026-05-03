from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ServiceTypeViewSet, ServiceOrderViewSet, ServiceMatchViewSet,
    ProviderAvailabilityViewSet
)

router = DefaultRouter()
router.register(r'types', ServiceTypeViewSet, basename='service-type')
router.register(r'orders', ServiceOrderViewSet, basename='service-order')
router.register(r'matches', ServiceMatchViewSet, basename='service-match')
router.register(r'providers', ProviderAvailabilityViewSet, basename='provider-availability')

urlpatterns = [
    path('', include(router.urls)),
]
