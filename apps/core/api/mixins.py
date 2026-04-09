from rest_framework import permissions
from apps.access.permissions import HasCapabilityPermission

class CapabilityPermissionMixin:
    """
    Mixin for ViewSets to handle capability-based permissions via a mapping.
    Define `capability_map` on the ViewSet.
    
    Example:
        capability_map = {
            'list': 'products.view',
            'retrieve': 'products.view',
            'create': 'products.manage',
            # ...
        }
    """
    capability_map = {}

    def get_permissions(self):
        # Default to base logic if capability_map is empty or action is not defined
        capability = self.capability_map.get(self.action)
        
        if capability:
            # If action is 'me', we might want standard IsAuthenticated
            # But the mapping can override it.
            return [HasCapabilityPermission(capability)()]
        
        # Fallback to standard internal mapping or default (IsAuthenticated)
        return super().get_permissions()
