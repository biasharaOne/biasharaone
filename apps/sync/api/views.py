from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.api.mixins import CapabilityPermissionMixin
from apps.core.api.views import TenantScopedViewSet
from apps.devices.models import RegisteredDevice
from apps.sync.models import SyncSession
from apps.sync.services.reconciliation import SyncReconciliationService

from .serializers import (
    SyncPullQuerySerializer,
    SyncPushPayloadSerializer,
    SyncSessionSerializer,
)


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


class SyncPushAPIView(APIView):
    """
    Receives offline transactions (sales, payments, stock deductions) from an OfflineBox
    and reconciles them idempotently into the central ledger.
    """

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        request=SyncPushPayloadSerializer,
        responses={200: OpenApiTypes.OBJECT},
        description="Push local offline sales, payments, and movements to cloud ledger.",
    )
    def post(self, request, *args, **kwargs):
        tenant = getattr(request.user, "tenant", None)
        if not tenant:
            return Response(
                {"detail": "Authentication requires an active tenant context."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = SyncPushPayloadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        device_id = serializer.validated_data.get("device_id")
        device = RegisteredDevice.objects.filter(id=device_id, tenant=tenant).first() if device_id else None

        result = SyncReconciliationService.reconcile_push_payload(
            tenant=tenant,
            device=device,
            payload=serializer.validated_data,
            user=request.user,
        )
        return Response(result, status=status.HTTP_200_OK)


class SyncPullAPIView(APIView):
    """
    Returns delta master data (products, prices, customers, users) changed since
    the provided timestamp, enabling offline edge nodes to stay up to date.
    """

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        parameters=[SyncPullQuerySerializer],
        responses={200: OpenApiTypes.OBJECT},
        description="Pull master catalog and customer deltas changed since a given timestamp.",
    )
    def get(self, request, *args, **kwargs):
        tenant = getattr(request.user, "tenant", None)
        if not tenant:
            return Response(
                {"detail": "Authentication requires an active tenant context."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        query_serializer = SyncPullQuerySerializer(data=request.query_params)
        query_serializer.is_valid(raise_exception=True)

        since = query_serializer.validated_data.get("since")
        raw_models = query_serializer.validated_data.get("models", "")
        models_list = [m.strip().lower() for m in raw_models.split(",") if m.strip()] or None

        delta = SyncReconciliationService.generate_pull_delta(
            tenant=tenant,
            since=since,
            models_requested=models_list,
        )
        return Response(delta, status=status.HTTP_200_OK)


class SyncStatusAPIView(APIView):
    """
    Returns edge-to-cloud synchronization status and device heartbeat.
    """

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        responses={200: OpenApiTypes.OBJECT},
        description="Check edge node sync status and last completed session.",
    )
    def get(self, request, *args, **kwargs):
        tenant = getattr(request.user, "tenant", None)
        if not tenant:
            return Response(
                {"detail": "Authentication requires an active tenant context."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        last_session = SyncSession.objects.filter(tenant=tenant).order_by("-started_at").first()

        return Response(
            {
                "tenant_id": str(tenant.id),
                "tenant_name": tenant.name,
                "server_time": timezone.now().isoformat(),
                "last_sync": (
                    {
                        "session_id": str(last_session.id),
                        "status": last_session.status,
                        "started_at": last_session.started_at.isoformat(),
                        "records_pushed": last_session.records_pushed,
                        "records_pulled": last_session.records_pulled,
                    }
                    if last_session
                    else None
                ),
            },
            status=status.HTTP_200_OK,
        )

