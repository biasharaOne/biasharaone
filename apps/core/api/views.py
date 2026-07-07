import json
import time
from datetime import timedelta
from typing import TYPE_CHECKING

import psutil
from dj_rest_auth.jwt_auth import JWTCookieAuthentication
from django.core.cache import cache
from django.db import connection
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django_redis import get_redis_connection
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.permissions import IsSystemAdmin
from apps.core.api.serializers import HealthCheckSerializer
from apps.core.models import SystemMetric


@ensure_csrf_cookie
def csrf_token_view(request, *args, **kwargs):
    """
    Sets the CSRF cookie for the client.
    Frontend calls this before login to obtain a valid CSRF token.
    """
    from django.http import JsonResponse
    from django.middleware.csrf import get_token

    return JsonResponse({"detail": "CSRF cookie set", "csrfToken": get_token(request)})


if TYPE_CHECKING:
    from apps.users.models.user import User as BiasharaUser


class TenantScopedViewSet(viewsets.GenericViewSet):
    """
    Strictly filters database queries preventing Tenant cross-contamination.
    Inherit this standard instead of DRF's GenericViewSet.
    """

    tenant_id_field = "tenant"

    def get_queryset(self):
        """
        Intercepts all Model/Database data extraction routines.
        """
        queryset = super().get_queryset()

        # If user is not authenticated reliably, return nothing.
        if getattr(self.request.user, "is_anonymous", True):
            return queryset.none()

        # SUPERUSER Context Matrix: Unlocks global routing using Headers/Subdomains
        if getattr(self.request.user, "is_superuser", False):
            # Check for explicitly supplied context via the TenantMiddleware
            tenant_id = getattr(self.request, "tenant_id", None)
            if tenant_id:
                return queryset.filter(**{self.tenant_id_field: tenant_id})
            # Failsafe: Never return raw untargeted data blocks accidentally!
            return queryset.none()

        # STANDARD Context Matrix: Zero-Trust hardcoded lock to the User's embedded tenant config.
        if hasattr(self.request.user, "tenant_id") and self.request.user.tenant_id:
            return queryset.filter(**{self.tenant_id_field: self.request.user.tenant_id})

        # Failsafe Catch-all
        return queryset.none()

    def perform_create(self, serializer):
        """
        Intercepts POST/creation routes locking records structurally to their parent contexts.
        """
        if getattr(self.request.user, "is_superuser", False):
            tenant_id = getattr(self.request, "tenant_id", None)
            if not tenant_id:
                # Provide strict developer context for tracking issues
                raise PermissionDenied(
                    "Superusers must supply explicit 'X-Tenant-ID' headers or context "
                    "subdomains when creating records.",
                )
            serializer.save(tenant=tenant_id)
        else:
            # We use 'tenant' as the keyword which DRF/Django resolves correctly to the FK
            from typing import cast

            user = cast("BiasharaUser", self.request.user)
            serializer.save(tenant=user.tenant)


class HealthCheckView(APIView):
    """
    Lightweight health check for production monitoring (UptimeRobot, K8s Liveness, etc.)
    """

    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = HealthCheckSerializer

    def get(self, request, *args, **kwargs):
        from typing import Any

        health: dict[str, Any] = {
            "status": "healthy",
            "checks": {
                "database": "down",
                "redis": "down",
                "cache": "down",
            },
        }

        # 1. Check Database
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            health["checks"]["database"] = "up"
        except Exception:
            health["status"] = "degraded"

        # 2. Check Redis (directly)
        try:
            redis_conn = get_redis_connection("default")
            redis_conn.ping()
            health["checks"]["redis"] = "up"
        except Exception:
            health["status"] = "degraded"

        # 3. Check Cache (Django Layer)
        try:
            cache.set("health_check", "ok", 10)
            if cache.get("health_check") == "ok":
                health["checks"]["cache"] = "up"
        except Exception:
            health["status"] = "degraded"

        if health["status"] == "healthy":
            return Response(health, status=status.HTTP_200_OK)
        return Response(health, status=status.HTTP_503_SERVICE_UNAVAILABLE)


class SystemMetricsAPIView(APIView):
    """
    Simulates real-time system metrics telemetry data.
    Requires SystemAdmin permissions.
    """

    permission_classes = [IsSystemAdmin]
    authentication_classes = [JWTCookieAuthentication]

    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    def get(self, request, *args, **kwargs):
        try:
            hours_param = request.query_params.get("hours", "24")
            hours = int(hours_param)
        except ValueError:
            hours = 24

        lookback = timezone.now() - timedelta(hours=hours)

        # Query real metrics from DB
        metrics = SystemMetric.objects.filter(created_at__gte=lookback).order_by("created_at")

        data_points = []
        for m in metrics:
            data_points.append(
                {
                    "time": m.created_at.isoformat(),
                    "latency": m.latency_ms,
                    "memory": m.memory_percent,
                    "cpu": m.cpu_percent,
                },
            )

        # Fallback: If no data yet (e.g. fresh deploy), provide a live snapshot
        if not data_points:
            cpu = psutil.cpu_percent()
            mem = psutil.virtual_memory().percent

            start = time.time()
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            lat = int((time.time() - start) * 1000)

            data_points.append(
                {
                    "time": timezone.now().isoformat(),
                    "latency": lat,
                    "memory": mem,
                    "cpu": cpu,
                },
            )

        # Fetch the last 100 API requests from Redis Buffer for real-time visibility
        recent_requests = []
        try:
            redis_conn = get_redis_connection("default")
            raw_logs = redis_conn.lrange("api_monitoring_logs", 0, 99)
            recent_requests = [json.loads(log.decode("utf-8")) for log in raw_logs if log]
        except Exception:  # noqa: S110
            pass

        response_data = {
            "system_metrics": data_points,
            "recent_api_requests": recent_requests,
        }

        return Response(response_data, status=status.HTTP_200_OK)
