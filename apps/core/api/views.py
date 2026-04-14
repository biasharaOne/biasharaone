from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied
from django.core.exceptions import ImproperlyConfigured
from .audit import AuditLogMixin

class TenantScopedViewSet(AuditLogMixin, viewsets.GenericViewSet):
    """
    Strictly filters database queries preventing Tenant cross-contamination.
    Inherit this standard instead of DRF's GenericViewSet.
    """
    tenant_id_field = "tenant"

    def get_queryset(self):
        """
        Intercepts all Model/Database data extraction routines.
        """
        queryset = super().get_queryset()
        
        # If user is not authenticated reliably, return nothing.
        if getattr(self.request.user, "is_anonymous", True):
            return queryset.none()

        # SUPERUSER Context Matrix: Unlocks global routing using Headers/Subdomains
        if getattr(self.request.user, "is_superuser", False):
            # Check for explicitly supplied context via the TenantMiddleware
            tenant_id = getattr(self.request, "tenant_id", None)
            if tenant_id:
                return queryset.filter(**{self.tenant_id_field: tenant_id})
            # Failsafe: Never return raw untargeted data blocks accidentally!
            return queryset.none()
            
        # STANDARD Context Matrix: Zero-Trust hardcoded lock to the User's embedded tenant config.
        if hasattr(self.request.user, "tenant_id") and self.request.user.tenant_id:
            return queryset.filter(**{self.tenant_id_field: self.request.user.tenant_id})
            
        # Failsafe Catch-all
        return queryset.none()

    def perform_create(self, serializer):
        """
        Intercepts POST/creation routes locking records structurally to their parent contexts.
        """
        if getattr(self.request.user, "is_superuser", False):
            tenant_id = getattr(self.request, "tenant_id", None)
            if not tenant_id:
                # Provide strict developer context for tracking issues
                raise PermissionDenied("Superusers must supply explicit 'X-Tenant-ID' headers or context subdomains when creating records.")
            serializer.save(tenant=tenant_id)
        else:
            # We use 'tenant' as the keyword which DRF/Django resolves correctly to the FK
            serializer.save(tenant=self.request.user.tenant)
