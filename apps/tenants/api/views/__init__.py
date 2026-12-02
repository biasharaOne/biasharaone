import logging

from dj_rest_auth.jwt_auth import JWTCookieAuthentication
from rest_framework import viewsets
from rest_framework.generics import GenericAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.tenants.api.permissions import IsTenantOwnerOrAdmin
from apps.tenants.api.permissions import IsTenantOwnerOrSystemAdmin
from apps.tenants.api.serializers import TenantBusinessProfileSerializer
from apps.tenants.api.serializers import TenantSerializer
from apps.tenants.models import Tenant
from apps.tenants.models import TenantBusinessProfile

logger = logging.getLogger(__name__)


class TenantViewSet(viewsets.ModelViewSet):
    """
    Management API for Tenants.
    """

    queryset = Tenant.objects.all()
    serializer_class = TenantSerializer
    authentication_classes = [JWTCookieAuthentication]
    filterset_fields = ["is_active", "base_currency"]
    search_fields = ["name", "subdomain"]
    ordering_fields = ["name", "created_at"]
    ordering = ["-created_at"]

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


class TenantProfileAPIView(GenericAPIView):
    """
    Endpoint to manage the TenantBusinessProfile.
    """

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsTenantOwnerOrAdmin]
    serializer_class = TenantBusinessProfileSerializer

    def get(self, request, *args, **kwargs):
        logger.info(f"PROFILE Action triggered for user: {request.user}")
        tenant = request.user.tenant
        if not tenant:
            logger.warning(f"User {request.user} has no tenant associated.")
            return Response({"detail": "No tenant associated with this user."}, status=403)

        profile, _ = TenantBusinessProfile.objects.get_or_create(tenant=tenant)
        serializer = self.get_serializer(profile)
        return Response(serializer.data)

    def put(self, request, *args, **kwargs):
        return self.patch(request, *args, **kwargs)

    def patch(self, request, *args, **kwargs):
        logger.info(f"PROFILE Action triggered for user: {request.user}")
        tenant = request.user.tenant
        if not tenant:
            logger.warning(f"User {request.user} has no tenant associated.")
            return Response({"detail": "No tenant associated with this user."}, status=403)

        profile, _ = TenantBusinessProfile.objects.get_or_create(tenant=tenant)
        serializer = self.get_serializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class TenantMeAPIView(GenericAPIView):
    """
    Endpoint to manage the current user's Tenant settings (currency, exchange rate).
    """

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsTenantOwnerOrAdmin]
    serializer_class = TenantSerializer

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsTenantOwnerOrAdmin()]

    def get(self, request, *args, **kwargs):
        logger.info(f"ME Action triggered for user: {request.user}")
        tenant = request.user.tenant
        if not tenant:
            logger.warning(f"User {request.user} has no tenant associated.")
            return Response({"detail": "No tenant associated with this user."}, status=403)

        serializer = self.get_serializer(tenant)
        return Response(serializer.data)

    def put(self, request, *args, **kwargs):
        return self.patch(request, *args, **kwargs)

    def patch(self, request, *args, **kwargs):
        logger.info(f"ME Action triggered for user: {request.user}")
        tenant = request.user.tenant
        if not tenant:
            logger.warning(f"User {request.user} has no tenant associated.")
            return Response({"detail": "No tenant associated with this user."}, status=403)

        serializer = self.get_serializer(tenant, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


DEFAULT_POS_SETTINGS = {
    "paper_size": "80mm",
    "receipt_header": "",
    "receipt_footer": "Merci pour votre visite !",
    "show_dual_currency": True,
    "allow_credit_sales": True,
    "allow_discounts": True,
    "allow_out_of_stock": False,
    "allow_product_click": True,
}


class TenantPosSettingsAPIView(GenericAPIView):
    """
    Manage POS receipt & checkout rules stored under Tenant.settings['pos'].
    """

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsTenantOwnerOrAdmin]
    serializer_class = TenantSerializer

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsTenantOwnerOrAdmin()]

    def _merged(self, tenant) -> dict:
        raw = tenant.settings if isinstance(tenant.settings, dict) else {}
        stored = raw.get("pos", {}) if isinstance(raw.get("pos"), dict) else {}
        return {**DEFAULT_POS_SETTINGS, **stored}

    def get(self, request, *args, **kwargs):
        tenant = request.user.tenant
        if not tenant:
            return Response({"detail": "No tenant associated with this user."}, status=403)
        return Response(self._merged(tenant))

    def patch(self, request, *args, **kwargs):
        tenant = request.user.tenant
        if not tenant:
            return Response({"detail": "No tenant associated with this user."}, status=403)

        current = self._merged(tenant)
        allowed_keys = set(DEFAULT_POS_SETTINGS.keys())
        for k, v in request.data.items():
            if k in allowed_keys:
                current[k] = v

        if current.get("paper_size") not in ("58mm", "80mm"):
            current["paper_size"] = "80mm"

        settings_obj = dict(tenant.settings) if isinstance(tenant.settings, dict) else {}
        settings_obj["pos"] = current
        tenant.settings = settings_obj
        tenant.save(update_fields=["settings"])
        return Response(current)
