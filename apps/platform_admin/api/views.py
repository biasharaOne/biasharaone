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
from .serializers import AuditLogSerializer, TenantCreateSerializer, GlobalUserSerializer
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
    serializer_class = GlobalUserSerializer
    pagination_class = BoutikaPagination

    def get_queryset(self):
        if not self.request.user.is_superuser:
            return User.objects.none()
        
        # Optimize with select_related for the nested tenant object
        queryset = User.objects.all().select_related("tenant").order_by('-date_joined')

        # 1. Filter by role
        role = self.request.query_params.get('role')
        if role:
            queryset = queryset.filter(role=role.lower())

        # 2. Filter by Active status
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')

        # 3. Filter by Tenant
        tenant_id = self.request.query_params.get('tenant_id')
        if tenant_id:
            queryset = queryset.filter(tenant_id=tenant_id)

        # 4. Search by Name or Email
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | Q(email__icontains=search)
            )

        return queryset


class UserStatsAPIView(APIView):
    """
    Provides high-level metrics for the global user management dashboard.
    """
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    def get(self, request, *args, **kwargs):
        from django.utils import timezone
        from datetime import timedelta
        
        today = timezone.now().date()
        
        stats = {
            "total_users": User.objects.count(),
            "active_today": User.objects.filter(last_login__date=today).count(),
            "pending_verification": User.objects.filter(is_verified=False).count(),
            "staff_count": User.objects.filter(role__in=[UserRole.STAFF, UserRole.ADMIN]).count(),
        }
        
        return Response(stats, status=status.HTTP_200_OK)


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

        # 4. Forensic User Search (Actor or Target)
        user_id = self.request.query_params.get("user_id")
        if user_id:
            from django.db.models import Q
            from django.contrib.contenttypes.models import ContentType
            from apps.users.models import User
            
            user_ct = ContentType.objects.get_for_model(User)
            queryset = queryset.filter(
                Q(user_id=user_id) | 
                Q(content_type=user_ct, object_id=user_id)
            )
        
        user_email = self.request.query_params.get("user_email")
        if user_email:
            queryset = queryset.filter(user__email__icontains=user_email)

        # 5. General Search (Cross-field)
        search = self.request.query_params.get("search")
        if search:
            from django.db.models import Q
            queryset = queryset.filter(
                Q(user__email__icontains=search) |
                Q(user__name__icontains=search) |
                Q(tenant__name__icontains=search) |
                Q(change_set__icontains=search) 
            )

        # 6. Tenant Filter
        tenant_id = self.request.query_params.get("tenant_id")
        if tenant_id:
            queryset = queryset.filter(tenant_id=tenant_id)

        return queryset


class UserToggleStatusAPIView(APIView):
    """
    Toggle is_active on a specific user.
    Prevents self-deactivation for security.
    """
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    def patch(self, request, pk, *args, **kwargs):
        try:
            user = User.objects.get(pk=pk)
            
            if user == request.user:
                return Response({"error": "You cannot deactivate your own account."}, status=status.HTTP_400_BAD_REQUEST)

            user.is_active = not user.is_active
            user.save()
            
            log_audit(user, AuditLog.Action.SYSTEM, user=request.user, change_set={"is_active": user.is_active})

            return Response({
                "message": f"User '{user.email}' status updated.",
                "is_active": user.is_active
            }, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)


class UserManualVerifyAPIView(APIView):
    """
    Manually mark a user as verified. 
    Synchronizes both User.is_verified and Allauth EmailAddress.verified.
    """
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    def post(self, request, pk, *args, **kwargs):
        from allauth.account.models import EmailAddress
        try:
            user = User.objects.get(pk=pk)
            user.is_verified = True
            user.save()
            
            # Synchronize with allauth
            EmailAddress.objects.update_or_create(
                user=user,
                email=user.email,
                defaults={"verified": True}
            )
            
            log_audit(user, AuditLog.Action.SYSTEM, user=request.user, change_set={"is_verified": True})

            return Response({"message": f"User '{user.email}' has been manually verified."}, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)


class UserResetPasswordAPIView(APIView):
    """
    Triggers a standard password reset email for a user.
    Uses dj_rest_auth/allauth infrastructure.
    """
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    def post(self, request, pk, *args, **kwargs):
        from dj_rest_auth.forms import AllAuthPasswordResetForm
        try:
            user = User.objects.get(pk=pk)
            
            # We simulate a reset request as if the user requested it
            # This ensures they get the standard, secure email.
            form = AllAuthPasswordResetForm(data={'email': user.email})
            if form.is_valid():
                form.save(request)
                
                log_audit(user, AuditLog.Action.SYSTEM, user=request.user, change_set={"action": "password_reset_triggered"})
                
                return Response({"message": f"Password reset email sent to '{user.email}'."}, status=status.HTTP_200_OK)
            
            return Response({"error": "Failed to generate reset link."}, status=status.HTTP_400_BAD_REQUEST)
            
        except User.DoesNotExist:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)


class UserImpersonateAPIView(APIView):
    """
    Directly impersonate a specific user ID.
    Reuses the ImpersonationToken handshake system.
    """
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    def post(self, request, pk, *args, **kwargs):
        try:
            target_user = User.objects.get(pk=pk)
            
            # Create the Magic Token
            impersonation = ImpersonationToken.objects.create(
                admin_user=request.user,
                target_user=target_user
            )

            impersonation_url = f"{settings.FRONTEND_URL}/auth/impersonate?token={impersonation.token}"
            
            return Response({
                "message": f"Impersonation URL generated for {target_user.email}.",
                "impersonation_url": impersonation_url,
                "expires_at": impersonation.expires_at,
            }, status=status.HTTP_200_OK)
            
        except User.DoesNotExist:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)


class UserForcePasswordChangeAPIView(APIView):
    """
    Toggle the 'must_change_password' flag for a user.
    """
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    def post(self, request, pk, *args, **kwargs):
        try:
            user = User.objects.get(pk=pk)
            user.must_change_password = not user.must_change_password
            user.save()
            
            log_audit(
                user, 
                AuditLog.Action.SYSTEM, 
                user=request.user, 
                change_set={"must_change_password": user.must_change_password}
            )

            return Response({
                "message": f"User '{user.email}' forced password change status: {user.must_change_password}",
                "must_change_password": user.must_change_password
            }, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)


class UserChangeRoleAPIView(APIView):
    """
    Change a user's role globally.
    STRICT SECURITY: Locked to Superusers only.
    """
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    def patch(self, request, pk, *args, **kwargs):
        # 1. Strict Superuser Check
        if not request.user.is_superuser:
            return Response(
                {"error": "Unauthorized. Only a Superuser can perform role migrations."}, 
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            user = User.objects.get(pk=pk)
            new_role = request.data.get("role")
            
            if not new_role or new_role.lower() not in [r.lower() for r, _ in UserRole.choices]:
                return Response(
                    {"error": f"Invalid role. Choices are: {[r for r, _ in UserRole.choices]}"}, 
                    status=status.HTTP_400_BAD_REQUEST
                )

            old_role = user.role
            user.role = new_role.lower()
            user.save()
            
            log_audit(
                user, 
                AuditLog.Action.SYSTEM, 
                user=request.user, 
                change_set={"role": {"from": old_role, "to": user.role}}
            )

            return Response({
                "message": f"User '{user.email}' role migrated from {old_role} to {user.role}.",
                "role": user.role
            }, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)


class UserRevokeSessionsAPIView(APIView):
    """
    Instantly blacklists all active JWT sessions for a user.
    Forces immediate logout across all devices.
    """
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    def delete(self, request, pk, *args, **kwargs):
        from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken
        try:
            user = User.objects.get(pk=pk)
            
            # Find all outstanding (valid/not yet expired) tokens for this user
            tokens = OutstandingToken.objects.filter(user=user)
            
            revoked_count = 0
            for token in tokens:
                # Add to blacklist if not already there
                _, created = BlacklistedToken.objects.get_or_create(token=token)
                if created:
                    revoked_count += 1
            
            log_audit(
                user, 
                AuditLog.Action.SYSTEM, 
                user=request.user, 
                change_set={"action": "global_session_revocation", "sessions_revoked": revoked_count}
            )

            if revoked_count == 0 and tokens.exists():
                return Response({
                    "message": f"All active sessions for '{user.email}' have already been revoked.",
                    "sessions_revoked": 0
                }, status=status.HTTP_200_OK)

            return Response({
                "message": f"Global logout successful. {revoked_count} active sessions revoked for '{user.email}'.",
                "sessions_revoked": revoked_count
            }, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)


class UserExportCSVAPIView(APIView):
    """
    Exports the user list to CSV format using a streaming response.
    Supports the same filtering as the GlobalUserListAPIView.
    """
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    def get(self, request, *args, **kwargs):
        import csv
        from django.http import StreamingHttpResponse

        class Echo:
            """An object that implements just the write method of the file-like interface."""
            def write(self, value):
                return value

        def get_user_data():
            # Use the same logic as the list view for consistency
            queryset = User.objects.all().select_related("tenant").order_by('-date_joined')
            
            # Apply filters
            role = request.query_params.get('role')
            if role:
                queryset = queryset.filter(role=role.lower())
            
            is_active = request.query_params.get('is_active')
            if is_active is not None:
                queryset = queryset.filter(is_active=is_active.lower() == 'true')
                
            tenant_id = request.query_params.get('tenant_id')
            if tenant_id:
                queryset = queryset.filter(tenant_id=tenant_id)

            header = ["ID", "Email", "Name", "Role", "Tenant", "Is Active", "Is Verified", "Joined Date", "Last Login"]
            yield header

            # Stream users in chunks
            for user in queryset.iterator(chunk_size=1000):
                yield [
                    str(user.id),
                    user.email,
                    user.name,
                    user.role.upper() if user.role else "USER",
                    user.tenant.name if user.tenant else "Platform",
                    "Yes" if user.is_active else "No",
                    "Yes" if user.is_verified else "No",
                    user.date_joined.strftime("%Y-%m-%d %H:%M:%S") if user.date_joined else "N/A",
                    user.last_login.strftime("%Y-%m-%d %H:%M:%S") if user.last_login else "Never",
                ]

        pseudo_buffer = Echo()
        writer = csv.writer(pseudo_buffer)
        response = StreamingHttpResponse(
            (writer.writerow(row) for row in get_user_data()),
            content_type="text/csv",
        )
        response['Content-Disposition'] = 'attachment; filename="boutika_users_export.csv"'
        
        log_audit(
            request.user, 
            AuditLog.Action.SYSTEM, 
            user=request.user, 
            change_set={"action": "user_export_csv", "filters": request.query_params}
        )
        
        return response
