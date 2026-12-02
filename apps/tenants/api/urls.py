from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import TenantMeAPIView
from .views import TenantPosSettingsAPIView
from .views import TenantProfileAPIView
from .views import TenantViewSet
from .views.subscription import SubscriptionUpgradeRequestCreationAPIView
from .views.subscription import TenantSubscriptionAPIView

router = DefaultRouter()
router.register("", TenantViewSet, basename="tenant")

app_name = "tenants"
urlpatterns = [
    path("profile/", TenantProfileAPIView.as_view(), name="tenant-profile"),
    path("me/", TenantMeAPIView.as_view(), name="tenant-me"),
    path("pos-settings/", TenantPosSettingsAPIView.as_view(), name="tenant-pos-settings"),
    path("subscription/", TenantSubscriptionAPIView.as_view(), name="subscription-current"),
    path(
        "subscription-upgrade-requests/",
        SubscriptionUpgradeRequestCreationAPIView.as_view(),
        name="subscription-upgrade",
    ),
    path("", include(router.urls)),
]
