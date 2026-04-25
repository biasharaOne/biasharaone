import logging

from dj_rest_auth.jwt_auth import JWTCookieAuthentication
from rest_framework import permissions
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.cache import boutika_cache_page
from apps.tenants.models import Tenant
from apps.tenants.models import TenantBusinessProfile

from .permissions import IsTenantOwnerOrAdmin, IsTenantOwnerOrSystemAdmin
from .serializers import TenantBusinessProfileSerializer
from .serializers import TenantSerializer

logger = logging.getLogger(__name__)


class TenantViewSet(viewsets.ModelViewSet):
    """
    Management API for Tenants.
    """

    queryset = Tenant.objects.all()
    serializer_class = TenantSerializer
    authentication_classes = [JWTCookieAuthentication]

    def get_permissions(self):
        if self.action == "destroy":
            return [IsTenantOwnerOrSystemAdmin()]
        # Default fallback for profile and me actions
        return [IsTenantOwnerOrAdmin()]

    def get_queryset(self):
        # Users only see their own tenant
        user = self.request.user
        if not user.is_authenticated or not user.tenant:
            return Tenant.objects.none()
        return super().get_queryset().filter(id=user.tenant.id)

    @action(detail=False, methods=["get", "put", "patch"], url_path="profile")
    def profile(self, request,  *args, **kwargs):
        """
        Endpoint to manage the TenantBusinessProfile.
        """
        logger.info(f"PROFILE Action triggered for user: {request.user}")
        tenant = request.user.tenant
        if not tenant:
            logger.warning(f"User {request.user} has no tenant associated.")
            return Response({"error": "No tenant associated with this user."}, status=403)

        profile, _ = TenantBusinessProfile.objects.get_or_create(tenant=tenant)

        if request.method == "GET":
            serializer = TenantBusinessProfileSerializer(profile)
            return Response(serializer.data)

        serializer = TenantBusinessProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    @action(detail=False, methods=["get", "put", "patch"], url_path="me")
    def me(self, request,  *args, **kwargs):
        """
        Endpoint to manage the current user's Tenant settings (currency, exchange rate).
        """
        logger.info(f"ME Action triggered for user: {request.user}")
        tenant = request.user.tenant
        if not tenant:
            logger.warning(f"User {request.user} has no tenant associated.")
            return Response({"error": "No tenant associated with this user."}, status=403)

        if request.method == "GET":
            serializer = TenantSerializer(tenant)
            return Response(serializer.data)

        serializer = TenantSerializer(tenant, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
