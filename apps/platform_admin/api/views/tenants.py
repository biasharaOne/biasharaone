import logging

from dj_rest_auth.jwt_auth import JWTCookieAuthentication
from django.conf import settings
from django.core.cache import cache
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import DestroyAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.permissions import IsSystemAdmin
from apps.core.models.audit import AuditLog
from apps.core.signals.audit import log_audit
from apps.tenants.api.serializers import TenantSerializer
from apps.tenants.models.tenant import Tenant
from apps.users.models import ImpersonationToken
from apps.users.models import User
from apps.users.models.choices import UserRole

logger = logging.getLogger(__name__)


class TenantStatusUpdateAPIView(APIView):
    """Toggle is_active on a tenant for System Admins."""

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    @extend_schema(request=None, responses={200: TenantSerializer})
    def patch(self, request, pk, *args, **kwargs):
        try:
            tenant = Tenant.objects.get(pk=pk)
            tenant.is_active = not tenant.is_active
            tenant.save()

            # Invalidate caches
            cache.delete("platform_admin_global_overview")
            cache.delete(f"tenant_overview_{tenant.id}")

            return Response(TenantSerializer(tenant).data, status=status.HTTP_200_OK)
        except Tenant.DoesNotExist:
            return Response({"detail": "Tenant not found"}, status=status.HTTP_404_NOT_FOUND)


class TenantDestroyAPIView(DestroyAPIView):
    """
    Soft-deletes a tenant.
    Inherits SoftDelete logic from the model.
    """

    queryset = Tenant.objects.all()
    serializer_class = TenantSerializer
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    def perform_destroy(self, instance):
        instance.delete()  # Performs soft-delete
        log_audit(instance, AuditLog.Action.DELETE)


class TenantImpersonationTokenAPIView(APIView):
    """
    Generates a secure, short-lived magic token for a target tenant.
    Allows a System Admin to see the platform as a Tenant Admin/Owner.
    """

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    @extend_schema(request=None, responses={200: OpenApiTypes.OBJECT})
    def post(self, request, pk, *args, **kwargs):
        try:
            tenant = Tenant.objects.get(pk=pk)

            # 1. Prioritize the OWNER of the tenant for the most accurate support view
            target_user = User.objects.filter(tenant=tenant, role=UserRole.TENANT_OWNER).first()

            # 2. Fallback to any ADMIN in that tenant
            if not target_user:
                target_user = User.objects.filter(tenant=tenant, role=UserRole.ADMIN).first()

            # 3. Final fallback to any user linked to this tenant
            if not target_user:
                target_user = User.objects.filter(tenant=tenant).first()

            if not target_user:
                return Response(
                    {"detail": f"No users found for tenant '{tenant.name}' to impersonate."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            # 4. Generate a secure, one-time-use Magic Token
            impersonation = ImpersonationToken.objects.create(
                admin_user=request.user,
                target_user=target_user,
            )

            # 5. Build the redirection URL using the standard FRONTEND_URL
            impersonation_url = f"{settings.FRONTEND_URL}/auth/impersonate?token={impersonation.token}"

            return Response(
                {
                    "message": f"Impersonation URL generated for {tenant.name}.",
                    "impersonation_url": impersonation_url,
                    "expires_at": impersonation.expires_at,
                    "target_user": {
                        "email": target_user.email,
                        "tenant_name": tenant.name,
                    },
                },
                status=status.HTTP_200_OK,
            )

        except Tenant.DoesNotExist:
            return Response({"detail": "Tenant not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.exception(f"Failed to generate impersonation token: {e!s}")
            return Response(
                {"detail": "Failed to generate access token."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
