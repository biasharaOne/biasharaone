from typing import TYPE_CHECKING

from django.utils import timezone
from rest_framework import permissions
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.notifications.api.serializers import DeviceSerializer
from apps.notifications.api.serializers import NotificationPreferenceSerializer
from apps.notifications.api.serializers import NotificationSerializer
from apps.notifications.models import Device
from apps.notifications.models import Notification
from apps.notifications.models import NotificationPreference

if TYPE_CHECKING:
    from apps.users.models.user import User as BoutikaUser


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Notification.objects.none()
    """
    ViewSet for viewing and managing user notifications.
    """

    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        from typing import cast

        user = cast("BoutikaUser", self.request.user)
        return Notification.objects.filter(user=user)

    @action(detail=True, methods=["patch"], url_path="read")
    def mark_as_read(self, request, pk=None, **kwargs):
        notification = self.get_object()
        notification.mark_as_read()
        return Response({"status": "notification marked as read"})

    @action(detail=False, methods=["patch"], url_path="read-all")
    def mark_all_as_read(self, request, **kwargs):
        self.get_queryset().filter(read_at__isnull=True).update(read_at=timezone.now())
        return Response({"status": "all notifications marked as read"})


class NotificationPreferenceViewSet(viewsets.ModelViewSet):
    queryset = NotificationPreference.objects.none()
    """
    ViewSet for managing notification preferences.
    """

    serializer_class = NotificationPreferenceSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        from typing import cast

        user = cast("BoutikaUser", self.request.user)
        return NotificationPreference.objects.filter(user=user)

    def perform_create(self, serializer):
        from typing import cast

        user = cast("BoutikaUser", self.request.user)
        serializer.save(user=user)


class DeviceViewSet(viewsets.ModelViewSet):
    queryset = Device.objects.none()
    """
    ViewSet for registering and managing devices for Push Notifications.
    """

    serializer_class = DeviceSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        from typing import cast

        user = cast("BoutikaUser", self.request.user)
        return Device.objects.filter(user=user)

    def perform_create(self, serializer):
        from typing import cast

        user = cast("BoutikaUser", self.request.user)
        serializer.save(user=user)
