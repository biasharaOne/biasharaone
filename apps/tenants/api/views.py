from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from ..models import Tenant, TenantBusinessProfile
from .serializers import TenantSerializer, TenantBusinessProfileSerializer

class TenantViewSet(viewsets.ModelViewSet):
    """
    Management API for Tenants.
    Users can only view/update their own tenant.
    """
    queryset = Tenant.objects.all()
    serializer_class = TenantSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # Users only see their own tenant
        return super().get_queryset().filter(id=self.request.user.tenant.id)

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
