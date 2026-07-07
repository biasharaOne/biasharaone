from rest_framework import viewsets

from apps.core.api.mixins import CapabilityPermissionMixin
from apps.core.api.views import TenantScopedViewSet
from apps.devices.models import RegisteredDevice

from .serializers import RegisteredDeviceSerializer


class RegisteredDeviceViewSet(CapabilityPermissionMixin, TenantScopedViewSet, viewsets.ModelViewSet):
    """
    Manage physical devices (Raspberry Pis, Tablets) registered to a shop.
    """

    serializer_class = RegisteredDeviceSerializer
    queryset = RegisteredDevice.objects.all()
    filterset_fields = ["device_type", "is_active", "is_online"]
    search_fields = ["name", "mac_address"]
    ordering_fields = ["name", "last_seen_at", "created_at"]
    ordering = ["-created_at"]

    capability_map = {
        "list": "platform.view",
        "retrieve": "platform.view",
        "create": "platform.manage",
        "update": "platform.manage",
        "partial_update": "platform.manage",
        "destroy": "platform.manage",
    }
