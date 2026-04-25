import logging
from django.core.cache import cache
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.generics import ListAPIView
from rest_framework import status
from dj_rest_auth.jwt_auth import JWTCookieAuthentication

from apps.tenants.models.tenant import Tenant
from apps.users.models import User
from apps.users.models.choices import UserRole
from apps.tenants.api.serializers import TenantSerializer
from apps.users.api.serializers.user import UserSerializer
from apps.core.pagination import BoutikaPagination

try:
    from apps.sales.models.sale import Sale
except ImportError:
    Sale = None

try:
    from apps.products.models.product import Product
except ImportError:
    Product = None

logger = logging.getLogger(__name__)


class PlatformOverviewAPIView(APIView):
    """
    Unified Endpoint providing high-level system overview data.
    Provides full access to System Admins and restrictive access to Tenant Admins.
    Includes caching for optimal performance.
    """
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        user = request.user

        # 1. System Admin full platform view
        if user.is_superuser:
            cache_key = "platform_admin_global_overview"
            cached_data = cache.get(cache_key)
            if cached_data:
                return Response(cached_data, status=status.HTTP_200_OK)

            data = {
                "role": "system_admin",
                "metrics": {
                    "total_tenants": Tenant.objects.count(),
                    "total_users": User.objects.count(),
                    "total_sales": Sale.objects.count() if Sale else 0,
                    "total_products": Product.objects.count() if Product else 0,
                },
                "tenants": []
            }

            for tenant in Tenant.objects.all():
                tenant_users = User.objects.filter(tenant=tenant).count()
                tenant_sales = Sale.objects.filter(tenant=tenant).count() if Sale else 0
                tenant_products = Product.objects.filter(tenant=tenant).count() if Product else 0

                data["tenants"].append({
                    "id": tenant.id,
                    "name": tenant.name,
                    "subdomain": tenant.subdomain,
                    "is_active": tenant.is_active,
                    "created_at": tenant.created_at,
                    "user_count": tenant_users,
                    "sales_count": tenant_sales,
                    "products_count": tenant_products,
                })
            
            cache.set(cache_key, data, timeout=60 * 5)  # Cache for 5 minutes
            return Response(data, status=status.HTTP_200_OK)

        # 2. Tenant Admin restrictive view
        if user.role == UserRole.ADMIN:
            tenant = user.tenant
            if not tenant:
                return Response({"error": "Admin user not associated with any tenant."}, status=status.HTTP_400_BAD_REQUEST)

            cache_key = f"tenant_overview_{tenant.id}"
            cached_data = cache.get(cache_key)
            if cached_data:
                return Response(cached_data, status=status.HTTP_200_OK)

            tenant_users = User.objects.filter(tenant=tenant).count()
            tenant_sales = Sale.objects.filter(tenant=tenant).count() if Sale else 0
            tenant_products = Product.objects.filter(tenant=tenant).count() if Product else 0

            data = {
                "role": "tenant_admin",
                "tenant": {
                    "id": tenant.id,
                    "name": tenant.name,
                    "subdomain": tenant.subdomain,
                    "is_active": tenant.is_active,
                },
                "metrics": {
                    "user_count": tenant_users,
                    "sales_count": tenant_sales,
                    "products_count": tenant_products,
                }
            }

            cache.set(cache_key, data, timeout=60 * 5)  # Cache for 5 minutes
            return Response(data, status=status.HTTP_200_OK)

        return Response({"error": "You do not have administrative privileges to access this data."}, status=status.HTTP_403_FORBIDDEN)


class TenantListAPIView(ListAPIView):
    """Paginated view of all tenants for System Admins with filtering capabilities."""
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = TenantSerializer
    pagination_class = BoutikaPagination

    def get_queryset(self):
        if not self.request.user.is_superuser:
            return Tenant.objects.none()
        
        queryset = Tenant.objects.all().order_by('-created_at')

        # 1. Filter by Active status
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')

        # 2. Search by Name or Subdomain
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(name__icontains=search) | queryset.filter(subdomain__icontains=search)

        return queryset


class GlobalUserListAPIView(ListAPIView):
    """Paginated view of all users for System Admins with filtering capabilities."""
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = UserSerializer
    pagination_class = BoutikaPagination

    def get_queryset(self):
        if not self.request.user.is_superuser:
            return User.objects.none()
        
        queryset = User.objects.all().order_by('-date_joined')

        # 1. Filter by role
        role = self.request.query_params.get('role')
        if role:
            queryset = queryset.filter(role=role.lower())

        # 2. Filter by Active status
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')

        # 3. Search by Name or Email
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(name__icontains=search) | queryset.filter(email__icontains=search)

        return queryset


class TenantToggleStatusAPIView(APIView):
    """Toggle is_active on a tenant for System Admins."""
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk, *args, **kwargs):
        if not request.user.is_superuser:
            return Response({"error": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)

        try:
            tenant = Tenant.objects.get(pk=pk)
            tenant.is_active = not tenant.is_active
            tenant.save()
            
            # Invalidate caches
            cache.delete("platform_admin_global_overview")
            cache.delete(f"tenant_overview_{tenant.id}")

            return Response({
                "message": f"Tenant '{tenant.name}' active state toggled.",
                "is_active": tenant.is_active
            }, status=status.HTTP_200_OK)
        except Tenant.DoesNotExist:
            return Response({"error": "Tenant not found"}, status=status.HTTP_404_NOT_FOUND)
