from rest_framework import permissions
from apps.core.cache import PermissionCacheService


class HasCapabilityPermission(permissions.BasePermission):
    """
    Custom DRF permission class that checks for specific capabilities.
    Usage:
        permission_classes = [HasCapabilityPermission('products.view')]
    """

    def __init__(self, capability):
        self.required_capability = capability

    def __call__(self):
        """Allows for dynamic instantiation in permission_classes list."""
        return self

    def has_permission(self, request, view):
        # Must be authenticated
        if not request.user or not request.user.is_authenticated:
            return False

        tenant_id = getattr(request.user, "tenant_id", None)
        perm_key = f"cap:{self.required_capability}"
        
        cached = PermissionCacheService.get_permission(request.user.id, perm_key, tenant_id=tenant_id)
        if cached is not None:
            return cached

        # 1. Role-based check (Global/Tenant capabilities)
        if not request.user.has_capability(self.required_capability):
            PermissionCacheService.set_permission(request.user.id, perm_key, False, tenant_id=tenant_id)
            return False

        # 2. Plan-based check (Subscription restrictions)
        from apps.billing.services.quota_service import QuotaService
        has_perm = QuotaService.can_access_capability(request.user.tenant, self.required_capability)
        
        PermissionCacheService.set_permission(request.user.id, perm_key, has_perm, tenant_id=tenant_id)
        return has_perm


class IsOwner(permissions.BasePermission):
    """
    Shortcut permission for Owner-only actions.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
            
        cached = PermissionCacheService.get_permission(request.user.id, "is_owner")
        if cached is not None:
            return cached
            
        has_perm = request.user.is_owner()
        PermissionCacheService.set_permission(request.user.id, "is_owner", has_perm)
        return has_perm


class IsSystemAdmin(permissions.BasePermission):
    """
    Shortcut permission for System Administrator (SuperUser) only actions.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
            
        cached = PermissionCacheService.get_permission(request.user.id, "is_system_admin")
        if cached is not None:
            return cached
            
        has_perm = request.user.is_system_admin()
        PermissionCacheService.set_permission(request.user.id, "is_system_admin", has_perm)
        return has_perm
