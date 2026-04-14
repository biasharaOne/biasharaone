from django.urls import path, include
from rest_framework.routers import DefaultRouter, SimpleRouter
from django.conf import settings
from .views import SystemPlanViewSet, SystemSubscriptionViewSet
from .views.me import MySubscriptionViewSet

if settings.DEBUG:
    router = DefaultRouter()
else:
    router = SimpleRouter()

# System Admin Endpoints
router.register("system/plans", SystemPlanViewSet, basename="system-plans")
router.register("system/subscriptions", SystemSubscriptionViewSet, basename="system-subscriptions")
router.register("my-subscription", MySubscriptionViewSet, basename="my-subscription")

app_name = "billing"

urlpatterns = [
    path("", include(router.urls)),
]
