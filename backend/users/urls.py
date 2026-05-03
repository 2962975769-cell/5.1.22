from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import UserViewSet, DriverProfileViewSet

router = DefaultRouter()
router.register(r'', UserViewSet, basename='user')
router.register(r'drivers', DriverProfileViewSet, basename='driver')

urlpatterns = [
    path('', include(router.urls)),
]
