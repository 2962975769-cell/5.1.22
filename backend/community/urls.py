from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CommunityCategoryViewSet, CommunityEventViewSet,
    EventRegistrationViewSet, EventCommentViewSet,
    CommunityPostViewSet, PostCommentViewSet
)

router = DefaultRouter()
router.register(r'categories', CommunityCategoryViewSet, basename='community-category')
router.register(r'events', CommunityEventViewSet, basename='community-event')
router.register(r'registrations', EventRegistrationViewSet, basename='event-registration')
router.register(r'event-comments', EventCommentViewSet, basename='event-comment')
router.register(r'posts', CommunityPostViewSet, basename='community-post')
router.register(r'post-comments', PostCommentViewSet, basename='post-comment')

urlpatterns = [
    path('', include(router.urls)),
]
