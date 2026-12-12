from typing import TYPE_CHECKING

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions
from rest_framework import status
from rest_framework import viewsets
from rest_framework.generics import GenericAPIView
from rest_framework.views import APIView
from rest_framework.response import Response

from apps.notifications.api.serializers import DeviceSerializer
from apps.notifications.api.serializers import NotificationPreferenceSerializer
from apps.notifications.api.serializers import NotificationSerializer
from apps.notifications.models import Device
from apps.notifications.models import Notification
from apps.notifications.models import NotificationPreference

if TYPE_CHECKING:
    from apps.users.models.user import User as BiasharaUser


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Notification.objects.none()
    """
    ViewSet for viewing and managing user notifications.
    """

    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["type"]
    search_fields = ["title", "message"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Notification.objects.none()
        from typing import cast

        user = cast("BiasharaUser", self.request.user)
        return Notification.objects.filter(user=user)


class NotificationReadStatusAPIView(APIView):
    """
    Mark a specific notification as read.
    """

    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, pk, *args, **kwargs):
        from typing import cast

        user = cast("BiasharaUser", request.user)
        notification = get_object_or_404(Notification, pk=pk, user=user)
        notification.mark_as_read()
        return Response(status=status.HTTP_204_NO_CONTENT)


class NotificationBulkReadStatusAPIView(APIView):
    """
    Mark all unread notifications for the user as read.
    """

    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, *args, **kwargs):
        from typing import cast

        user = cast("BiasharaUser", request.user)
        Notification.objects.filter(user=user, read_at__isnull=True).update(read_at=timezone.now())
        return Response(status=status.HTTP_204_NO_CONTENT)


class NotificationPreferenceViewSet(viewsets.ModelViewSet):
    queryset = NotificationPreference.objects.none()
    """
    ViewSet for managing notification preferences.
    """

    serializer_class = NotificationPreferenceSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["category"]
    search_fields = ["type"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return NotificationPreference.objects.none()
        from typing import cast

        user = cast("BiasharaUser", self.request.user)
        return NotificationPreference.objects.filter(user=user)

    def perform_create(self, serializer):
        from typing import cast

        user = cast("BiasharaUser", self.request.user)
        serializer.save(user=user)


class DeviceViewSet(viewsets.ModelViewSet):
    queryset = Device.objects.none()
    """
    ViewSet for registering and managing devices for Push Notifications.
    """

    serializer_class = DeviceSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["device_type", "is_active"]
    search_fields = ["name", "registration_id"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Device.objects.none()
        from typing import cast

        user = cast("BiasharaUser", self.request.user)
        return Device.objects.filter(user=user)

    def perform_create(self, serializer):
        from typing import cast

        user = cast("BiasharaUser", self.request.user)
        serializer.save(user=user)
