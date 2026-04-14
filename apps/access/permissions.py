from rest_framework import permissions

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
            
        # 1. Role-based check (Global/Tenant capabilities)
        if not request.user.has_capability(self.required_capability):
            return False

        # 2. Plan-based check (Subscription restrictions)
        from apps.billing.services.quota_service import QuotaService
        if not QuotaService.can_access_capability(request.user.tenant, self.required_capability):
            return False
            
        return True


class IsOwner(permissions.BasePermission):
    """
    Shortcut permission for Owner-only actions.
    """
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.is_owner()


class IsSystemAdmin(permissions.BasePermission):
    """
    Shortcut permission for System Administrator (SuperUser) only actions.
    """
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.is_system_admin()
