from django.utils.decorators import method_decorator
from rest_framework import permissions
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.cache import boutika_cache_page
from apps.tenants.models import Tenant
from apps.tenants.models import TenantBusinessProfile

from .serializers import TenantBusinessProfileSerializer
from .serializers import TenantSerializer


class TenantViewSet(viewsets.ModelViewSet):
    """
    Management API for Tenants.
    """

    queryset = Tenant.objects.all()
    serializer_class = TenantSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # Users only see their own tenant
        user = self.request.user
        assert user.is_authenticated
        assert user.tenant is not None
        return super().get_queryset().filter(id=user.tenant.id)

    @method_decorator(boutika_cache_page(60 * 60 * 24))  # 24 hours
    @action(detail=False, methods=["get", "put", "patch"], url_path="profile")
    def profile(self, request):
        """
        Endpoint to manage the TenantBusinessProfile.
        """
        tenant = request.user.tenant
        profile, _ = TenantBusinessProfile.objects.get_or_create(tenant=tenant)

        if request.method == "GET":
            serializer = TenantBusinessProfileSerializer(profile)
            return Response(serializer.data)

        serializer = TenantBusinessProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
