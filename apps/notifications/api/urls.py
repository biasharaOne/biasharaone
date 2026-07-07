from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.notifications.api.views import DeviceViewSet
from apps.notifications.api.views import NotificationBulkReadStatusAPIView
from apps.notifications.api.views import NotificationPreferenceViewSet
from apps.notifications.api.views import NotificationReadStatusAPIView
from apps.notifications.api.views import NotificationViewSet

app_name = "notifications"

router = DefaultRouter()
router.register("notifications", NotificationViewSet, basename="notification")
router.register("preferences", NotificationPreferenceViewSet, basename="preference")
router.register("devices", DeviceViewSet, basename="device")

urlpatterns = [
    path(
        "notifications/<uuid:pk>/read-status/",
        NotificationReadStatusAPIView.as_view(),
        name="notification-mark-as-read",
    ),
    path(
        "notifications/bulk-read-status/",
        NotificationBulkReadStatusAPIView.as_view(),
        name="notification-mark-all-as-read",
    ),
    path("", include(router.urls)),
]
