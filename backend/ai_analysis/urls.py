from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    DrivingSafetyScoreViewSet, EnergySavingSuggestionViewSet,
    DrivingPatternViewSet, AIReportViewSet
)

router = DefaultRouter()
router.register(r'safety-scores', DrivingSafetyScoreViewSet, basename='safety-score')
router.register(r'energy-suggestions', EnergySavingSuggestionViewSet, basename='energy-suggestion')
router.register(r'driving-patterns', DrivingPatternViewSet, basename='driving-pattern')
router.register(r'reports', AIReportViewSet, basename='ai-report')

urlpatterns = [
    path('', include(router.urls)),
]
