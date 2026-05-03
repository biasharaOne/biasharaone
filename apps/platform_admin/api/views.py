import logging
from django.db import models
from django.db.models import Q
from django.core.cache import cache
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.generics import ListAPIView
from rest_framework import status
from dj_rest_auth.jwt_auth import JWTCookieAuthentication

from apps.tenants.models.tenant import Tenant
from apps.users.models import User, ImpersonationToken
from apps.users.models.choices import UserRole
from apps.tenants.api.serializers import TenantSerializer
from apps.users.api.serializers.user import UserSerializer
from apps.core.pagination import BoutikaPagination
from apps.core.models.audit import AuditLog
from .serializers import AuditLogSerializer, TenantCreateSerializer
from apps.access.permissions import IsSystemAdmin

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
    permission_classes = [IsSystemAdmin]
    serializer_class = TenantSerializer
    pagination_class = BoutikaPagination

    def get_queryset(self):
        if not self.request.user.is_superuser:
            return Tenant.objects.none()
        
        # Optimize with select_related to avoid N+1 on nested serializers/fields
        queryset = Tenant.objects.all().select_related(
            "business_profile", 
            "subscription", 
            "subscription__plan"
        ).order_by("-created_at")

        # 1. Filter by Active status
        is_active = self.request.query_params.get("is_active")
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == "true")

        # 2. Filter by Subscription Plan
        plan_slug = self.request.query_params.get("plan")
        if plan_slug:
            queryset = queryset.filter(subscription__plan__slug=plan_slug.lower())

        # 3. Granular Filters
        uuid_param = self.request.query_params.get("uuid")
        if uuid_param:
            queryset = queryset.filter(id=uuid_param)

        name_param = self.request.query_params.get("name")
        if name_param:
            queryset = queryset.filter(name__icontains=name_param)

        # 4. Global Search (Name, Subdomain, or Business Email)
        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | 
                Q(subdomain__icontains=search) |
                Q(business_profile__email__icontains=search)
            )

        return queryset

    def post(self, request, *args, **kwargs):
        """Onboard a new organization."""
        serializer = TenantCreateSerializer(data=request.data, context={"request": request})
        if serializer.is_valid():
            tenant = serializer.save()
            
            # Return detail of the created tenant
            result = {
                "id": str(tenant.id),
                "name": tenant.name,
                "subdomain": tenant.subdomain,
                "status": "active" if tenant.is_active else "inactive",
                "created_at": tenant.created_at
            }
            
            # Log the onboarding action
            log_audit(tenant, AuditLog.Action.CREATE, user=request.user)
            
            return Response(result, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



class GlobalUserListAPIView(ListAPIView):
    """Paginated view of all users for System Admins with filtering capabilities."""
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]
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


from rest_framework.generics import ListAPIView, DestroyAPIView
from rest_framework_simplejwt.tokens import RefreshToken
from apps.core.signals.audit import log_audit


class TenantToggleStatusAPIView(APIView):
    """Toggle is_active on a tenant for System Admins."""
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    def patch(self, request, pk, *args, **kwargs):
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

class TenantDestroyAPIView(DestroyAPIView):
    """
    Soft-deletes a tenant. 
    Inherits SoftDelete logic from the model.
    """
    queryset = Tenant.objects.all()
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    def perform_destroy(self, instance):
        instance.delete()  # Performs soft-delete
        log_audit(instance, AuditLog.Action.DELETE)


class TenantImpersonateAPIView(APIView):
    """
    Generates a secure, short-lived magic token for a target tenant.
    Allows a System Admin to see the platform as a Tenant Admin/Owner.
    """
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    def post(self, request, pk, *args, **kwargs):
        try:
            tenant = Tenant.objects.get(pk=pk)
            
            # 1. Prioritize the OWNER of the tenant for the most accurate support view
            target_user = User.objects.filter(tenant=tenant, role=UserRole.OWNER).first()
            
            # 2. Fallback to any ADMIN in that tenant
            if not target_user:
                target_user = User.objects.filter(tenant=tenant, role=UserRole.ADMIN).first()
            
            # 3. Final fallback to any user linked to this tenant
            if not target_user:
                target_user = User.objects.filter(tenant=tenant).first()
            
            if not target_user:
                return Response(
                    {"error": f"No users found for tenant '{tenant.name}' to impersonate."}, 
                    status=status.HTTP_404_NOT_FOUND
                )

            # 4. Generate a secure, one-time-use Magic Token
            impersonation = ImpersonationToken.objects.create(
                admin_user=request.user,
                target_user=target_user
            )

            # 5. Build the redirection URL using the standard FRONTEND_URL
            impersonation_url = f"{settings.FRONTEND_URL}/auth/impersonate?token={impersonation.token}"
            
            return Response({
                "message": f"Impersonation URL generated for {tenant.name}.",
                "impersonation_url": impersonation_url,
                "expires_at": impersonation.expires_at,
                "target_user": {
                    "email": target_user.email,
                    "tenant_name": tenant.name
                }
            }, status=status.HTTP_200_OK)
            
        except Tenant.DoesNotExist:
            return Response({"error": "Tenant not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"Failed to generate impersonation token: {str(e)}")
            return Response({"error": "Failed to generate access token."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AuditLogListAPIView(ListAPIView):
    """
    Paginated view of all platform audit logs for System Admins.
    Supports filtering by tenant, action, user, and content type.
    """
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]
    serializer_class = AuditLogSerializer
    pagination_class = BoutikaPagination

    def get_queryset(self):
        queryset = AuditLog.objects.all().select_related("tenant", "user", "content_type").order_by("-created_at")

        # 1. Action & Severity Filters
        action_param = self.request.query_params.get("action")
        if action_param:
            queryset = queryset.filter(action=action_param.upper())

        severity = self.request.query_params.get("severity")
        if severity:
            severity = severity.upper()
            critical_actions = [AuditLog.Action.DELETE, AuditLog.Action.LOGIN_FAILED]
            warning_actions = [AuditLog.Action.RESTORE, AuditLog.Action.SYSTEM]
            if severity == "CRITICAL":
                queryset = queryset.filter(action__in=critical_actions)
            elif severity == "WARNING":
                queryset = queryset.filter(action__in=warning_actions)
            elif severity == "INFO":
                queryset = queryset.exclude(action__in=critical_actions + warning_actions)

        # 2. Date Range Filter (Inclusive YYYY-MM-DD)
        from datetime import datetime
        date_from = self.request.query_params.get("date_from")
        if date_from:
            try:
                # Explicit conversion ensures DB driver compatibility
                df = datetime.strptime(date_from, "%Y-%m-%d").date()
                queryset = queryset.filter(created_at__date__gte=df)
            except (ValueError, TypeError):
                pass

        date_to = self.request.query_params.get("date_to")
        if date_to:
            try:
                dt = datetime.strptime(date_to, "%Y-%m-%d").date()
                queryset = queryset.filter(created_at__date__lte=dt)
            except (ValueError, TypeError):
                pass

        # 3. Category & Content Type Filters
        category = self.request.query_params.get("category")
        if category:
            category_mapping = {
                "security": ["user", "login", "session"],
                "finance": ["payment", "invoice", "subscription"],
                "inventory": ["product", "stock", "category"],
                "tenants": ["tenant", "domain"],
            }
            models = category_mapping.get(category.lower())
            if models:
                queryset = queryset.filter(content_type__model__in=models)

        content_type_param = self.request.query_params.get("content_type")
        if content_type_param:
            queryset = queryset.filter(content_type__model=content_type_param.lower())

        # 4. Operator Search (ID or Email)
        user_id = self.request.query_params.get("user_id")
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        
        user_email = self.request.query_params.get("user_email")
        if user_email:
            queryset = queryset.filter(user__email__icontains=user_email)

        # 5. General Search (Cross-field)
        search = self.request.query_params.get("search")
        if search:
            from django.db.models import Q
            queryset = queryset.filter(
                Q(user__email__icontains=search) |
                Q(tenant__name__icontains=search) |
                Q(change_set__icontains=search) # JSON search support varies by DB, but works in Postgres
            )

        # 6. Tenant Filter
        tenant_id = self.request.query_params.get("tenant_id")
        if tenant_id:
            queryset = queryset.filter(tenant_id=tenant_id)

        return queryset
