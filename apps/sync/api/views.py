from rest_framework import viewsets

from apps.core.api.mixins import CapabilityPermissionMixin
from apps.core.api.views import TenantScopedViewSet
from apps.sync.models import SyncSession

from .serializers import SyncSessionSerializer


class SyncSessionViewSet(CapabilityPermissionMixin, TenantScopedViewSet, viewsets.ReadOnlyModelViewSet):
    """
    View sync logs for devices.
    """

    serializer_class = SyncSessionSerializer
    queryset = SyncSession.objects.all().select_related("device")
    filterset_fields = ["status", "device"]
    search_fields = ["device__name", "error_message"]
    ordering_fields = ["started_at", "created_at"]
    ordering = ["-started_at"]

    capability_map = {
        "list": "platform.view",
        "retrieve": "platform.view",
    }
