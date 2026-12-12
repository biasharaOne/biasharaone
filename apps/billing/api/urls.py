from django.conf import settings
from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter
from rest_framework.routers import SimpleRouter

from .views import SystemPlanViewSet
from .views import SystemSubscriptionViewSet
from .views.me import MySubscriptionUsageAPIView
from .views.me import MySubscriptionViewSet
from .views.system import SystemSubscriptionCancellationAPIView

router = DefaultRouter() if settings.DEBUG else SimpleRouter()

# System Admin Endpoints
router.register("system/plans", SystemPlanViewSet, basename="system-plans")
router.register("system/subscriptions", SystemSubscriptionViewSet, basename="system-subscriptions")
router.register("my-subscription", MySubscriptionViewSet, basename="my-subscription")

app_name = "billing"

urlpatterns = [
    path(
        "system/subscriptions/<uuid:pk>/cancellation/",
        SystemSubscriptionCancellationAPIView.as_view(),
        name="system-subscriptions-cancel",
    ),
    path("my-subscription/usage/", MySubscriptionUsageAPIView.as_view(), name="my-subscription-usage"),
    path("", include(router.urls)),
]
