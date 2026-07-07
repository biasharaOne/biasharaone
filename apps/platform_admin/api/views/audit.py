from datetime import datetime

from dj_rest_auth.jwt_auth import JWTCookieAuthentication
from rest_framework.generics import ListAPIView

from apps.access.permissions import IsSystemAdmin
from apps.core.models.audit import AuditLog
from apps.core.pagination import BiasharaPagination
from apps.platform_admin.api.serializers import AuditLogSerializer


class AuditLogListAPIView(ListAPIView):
    """
    Paginated view of all platform audit logs for System Admins.
    Supports filtering by tenant, action, user, and content type.
    """

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]
    serializer_class = AuditLogSerializer
    pagination_class = BiasharaPagination
    filterset_fields = ["action", "user", "tenant"]
    search_fields = ["user__email", "user__name", "tenant__name"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        from django.db.models import Q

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
        date_from = self.request.query_params.get("date_from")
        if date_from:
            try:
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
            from django.contrib.contenttypes.models import ContentType

            from apps.users.models import User

            user_ct = ContentType.objects.get_for_model(User)
            queryset = queryset.filter(
                Q(user_id=user_id) | Q(content_type=user_ct, object_id=user_id),
            )

        user_email = self.request.query_params.get("user_email")
        if user_email:
            queryset = queryset.filter(user__email__icontains=user_email)

        # 5. General Search (Cross-field)
        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(
                Q(user__email__icontains=search)
                | Q(user__name__icontains=search)
                | Q(tenant__name__icontains=search)
                | Q(change_set__icontains=search),
            )

        # 6. Tenant Filter
        tenant_id = self.request.query_params.get("tenant_id")
        if tenant_id:
            queryset = queryset.filter(tenant_id=tenant_id)

        # 7. Plan Filter (Logs for all tenants on this plan)
        plan_slug = self.request.query_params.get("plan")
        if plan_slug:
            queryset = queryset.filter(tenant__subscription__plan__slug=plan_slug.lower())

        plan_id = self.request.query_params.get("plan_id")
        if plan_id:
            queryset = queryset.filter(tenant__subscription__plan_id=plan_id)  # type: ignore[misc]

        return queryset
