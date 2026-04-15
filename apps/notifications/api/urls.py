from rest_framework.routers import DefaultRouter

from apps.notifications.api.views import DeviceViewSet
from apps.notifications.api.views import NotificationPreferenceViewSet
from apps.notifications.api.views import NotificationViewSet

app_name = "notifications"

router = DefaultRouter()
router.register("notifications", NotificationViewSet, basename="notification")
router.register("preferences", NotificationPreferenceViewSet, basename="preference")
router.register("devices", DeviceViewSet, basename="device")

urlpatterns = router.urls
