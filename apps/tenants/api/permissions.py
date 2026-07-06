from rest_framework.permissions import BasePermission

from apps.users.models.choices import UserRole
from apps.core.cache import PermissionCacheService


class IsSystemAdmin(BasePermission):
    """Allows access only to system administrators (superusers)."""

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
            
        cached = PermissionCacheService.get_permission(request.user.id, "is_superuser")
        if cached is not None:
            return cached
            
        has_perm = request.user.is_superuser
        PermissionCacheService.set_permission(request.user.id, "is_superuser", has_perm)
        return has_perm


class IsTenantOwner(BasePermission):
    """Allows access only to the owner of the tenant."""

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
            
        cached = PermissionCacheService.get_permission(request.user.id, "tenant_owner")
        if cached is not None:
            return cached
            
        if request.user.is_superuser:
            has_perm = True
        else:
            has_perm = request.user.role == UserRole.OWNER
            
        PermissionCacheService.set_permission(request.user.id, "tenant_owner", has_perm)
        return has_perm


class IsTenantOwnerOrAdmin(BasePermission):
    """Allows access to tenant owners or administrative users of the company."""

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
            
        cached = PermissionCacheService.get_permission(request.user.id, "tenant_owner_or_admin")
        if cached is not None:
            return cached
            
        if request.user.is_superuser:
            has_perm = True
        else:
            has_perm = request.user.role in [UserRole.OWNER, UserRole.ADMIN]
            
        PermissionCacheService.set_permission(request.user.id, "tenant_owner_or_admin", has_perm)
        return has_perm


class IsTenantOwnerOrSystemAdmin(BasePermission):
    """Allows access to tenant owners or platform superusers."""

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
            
        cached = PermissionCacheService.get_permission(request.user.id, "tenant_owner_or_system_admin")
        if cached is not None:
            return cached
            
        has_perm = request.user.is_superuser or request.user.role == UserRole.OWNER
        PermissionCacheService.set_permission(request.user.id, "tenant_owner_or_system_admin", has_perm)
        return has_perm
