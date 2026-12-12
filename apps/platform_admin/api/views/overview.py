import logging

from dj_rest_auth.jwt_auth import JWTCookieAuthentication
from django.core.cache import cache
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.permissions import IsSystemAdmin
from apps.core.models.audit import AuditLog
from apps.core.pagination import BiasharaPagination
from apps.core.signals.audit import log_audit
from apps.platform_admin.api.serializers import GlobalUserSerializer
from apps.platform_admin.api.serializers import TenantCreateSerializer
from apps.tenants.api.serializers import TenantSerializer
from apps.tenants.models.tenant import Tenant
from apps.users.models import User
from apps.users.models.choices import UserRole

try:
    from apps.sales.models.sale import Sale
except ImportError:
    Sale = None  # type: ignore

try:
    from apps.products.models.product import Product
except ImportError:
    Product = None  # type: ignore

logger = logging.getLogger(__name__)


class PlatformOverviewAPIView(APIView):
    """
    Unified Endpoint providing high-level system overview data.
    Provides full access to System Admins and restrictive access to Tenant Admins.
    Includes caching for optimal performance.
    """

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: OpenApiTypes.OBJECT})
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
                    "total_sales": Sale.objects.count() if Sale is not None else 0,
                    "total_products": Product.objects.count() if Product is not None else 0,
                },
                "tenants": [],
            }

            for tenant in Tenant.objects.all():
                tenant_users = User.objects.filter(tenant=tenant).count()
                tenant_sales = Sale.objects.filter(tenant=tenant).count() if Sale is not None else 0
                tenant_products = Product.objects.filter(tenant=tenant).count() if Product is not None else 0

                data["tenants"].append(  # type: ignore[attr-defined]
                    {
                        "id": tenant.id,
                        "name": tenant.name,
                        "subdomain": tenant.subdomain,
                        "is_active": tenant.is_active,
                        "created_at": tenant.created_at,
                        "user_count": tenant_users,
                        "sales_count": tenant_sales,
                        "products_count": tenant_products,
                    },
                )

            cache.set(cache_key, data, timeout=60 * 5)  # Cache for 5 minutes
            return Response(data, status=status.HTTP_200_OK)

        # 2. Tenant Admin restrictive view
        if user.role == UserRole.ADMIN:
            tenant = user.tenant
            if not tenant:
                return Response(
                    {"detail": "Admin user not associated with any tenant."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            cache_key = f"tenant_overview_{tenant.id}"
            cached_data = cache.get(cache_key)
            if cached_data:
                return Response(cached_data, status=status.HTTP_200_OK)

            tenant_users = User.objects.filter(tenant=tenant).count()
            tenant_sales = Sale.objects.filter(tenant=tenant).count() if Sale is not None else 0
            tenant_products = Product.objects.filter(tenant=tenant).count() if Product is not None else 0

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
                },
            }

            cache.set(cache_key, data, timeout=60 * 5)  # Cache for 5 minutes
            return Response(data, status=status.HTTP_200_OK)

        return Response(
            {"detail": "You do not have administrative privileges to access this data."},
            status=status.HTTP_403_FORBIDDEN,
        )


class TenantListAPIView(ListAPIView):
    """Paginated view of all tenants for System Admins with filtering capabilities."""

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]
    serializer_class = TenantSerializer
    pagination_class = BiasharaPagination
    filterset_fields = ["is_active"]
    search_fields = ["name", "subdomain", "business_profile__email"]
    ordering_fields = ["name", "created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        if not self.request.user.is_superuser:
            return Tenant.objects.none()

        # Optimize with select_related to avoid N+1 on nested serializers/fields
        queryset = (
            Tenant.objects.all()
            .select_related(
                "business_profile",
                "subscription",
                "subscription__plan",
            )
            .order_by("-created_at")
        )

        # 1. Filter by Active status
        is_active = self.request.query_params.get("is_active")
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == "true")

        # 2. Filter by Subscription Plan
        plan_slug = self.request.query_params.get("plan")
        if plan_slug:
            queryset = queryset.filter(subscription__plan__slug=plan_slug.lower())

        plan_id = self.request.query_params.get("plan_id")
        if plan_id:
            queryset = queryset.filter(subscription__plan_id=plan_id)  # type: ignore[misc]

        # 3. Granular Filters
        uuid_param = self.request.query_params.get("uuid")
        if uuid_param:
            queryset = queryset.filter(id=uuid_param)

        name_param = self.request.query_params.get("name")
        if name_param:
            queryset = queryset.filter(name__icontains=name_param)

        # 4. Global Search (Name, Subdomain, or Business Email)
        from django.db.models import Q

        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(subdomain__icontains=search)
                | Q(business_profile__email__icontains=search),
            )

        return queryset

    def post(self, request, *args, **kwargs):
        """Onboard a new organization."""
        serializer = TenantCreateSerializer(data=request.data, context={"request": request})
        if serializer.is_valid():
            tenant = serializer.save()

            result = {
                "id": str(tenant.id),
                "name": tenant.name,
                "subdomain": tenant.subdomain,
                "status": "active" if tenant.is_active else "inactive",
                "created_at": tenant.created_at,
            }

            log_audit(tenant, AuditLog.Action.CREATE, user=request.user)

            return Response(result, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class GlobalUserListAPIView(ListAPIView):
    """Paginated view of all users for System Admins with filtering capabilities."""

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]
    serializer_class = GlobalUserSerializer
    pagination_class = BiasharaPagination
    filterset_fields = ["role", "is_active", "tenant_id"]
    search_fields = ["name", "email"]
    ordering_fields = ["name", "email", "date_joined"]
    ordering = ["-date_joined"]

    def get_queryset(self):
        if not self.request.user.is_superuser:
            return User.objects.none()

        # Optimize with select_related for the nested tenant object
        queryset = User.objects.all().select_related("tenant").order_by("-date_joined")

        # 1. Filter by role
        role = self.request.query_params.get("role")
        if role:
            queryset = queryset.filter(role=role.lower())

        # 2. Filter by Active status
        is_active = self.request.query_params.get("is_active")
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == "true")

        # 3. Filter by Tenant
        tenant_id = self.request.query_params.get("tenant_id")
        if tenant_id:
            queryset = queryset.filter(tenant_id=tenant_id)

        # 4. Filter by Subscription Plan
        plan_slug = self.request.query_params.get("plan")
        if plan_slug:
            queryset = queryset.filter(tenant__subscription__plan__slug=plan_slug.lower())

        plan_id = self.request.query_params.get("plan_id")
        if plan_id:
            queryset = queryset.filter(tenant__subscription__plan_id=plan_id)

        # 5. Search by Name or Email
        from django.db.models import Q

        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | Q(email__icontains=search),
            )

        return queryset


class UserStatsAPIView(APIView):
    """
    Provides high-level metrics for the global user management dashboard.
    """

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    def get(self, request, *args, **kwargs):
        from django.utils import timezone

        today = timezone.now().date()

        stats = {
            "total_users": User.objects.count(),
            "active_today": User.objects.filter(last_login__date=today).count(),
            "pending_verification": User.objects.filter(is_verified=False).count(),
            "staff_count": User.objects.filter(
                role__in=[UserRole.STAFF_MANAGER, UserRole.STAFF_CASHIER, UserRole.ADMIN],
            ).count(),
        }

        return Response(stats, status=status.HTTP_200_OK)
