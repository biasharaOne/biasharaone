from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import TenantViewSet
from .views.subscription import (
    SubscriptionCurrentDetailAPIView,
    SubscriptionUpgradeRequestAPIView
)

router = DefaultRouter()
router.register("", TenantViewSet, basename="tenant")

app_name = "tenants"
urlpatterns = [
    path("subscription/current/", SubscriptionCurrentDetailAPIView.as_view(), name="subscription-current"),
    path("subscription/upgrade/", SubscriptionUpgradeRequestAPIView.as_view(), name="subscription-upgrade"),
    path("", include(router.urls)),
]
