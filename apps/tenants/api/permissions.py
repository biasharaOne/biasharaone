from rest_framework.permissions import BasePermission

from apps.users.models.choices import UserRole


class IsSystemAdmin(BasePermission):
    """Allows access only to system administrators (superusers)."""

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.is_superuser


class IsTenantOwner(BasePermission):
    """Allows access only to the owner of the tenant."""

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.user.is_superuser:
            return True
        return request.user.role == UserRole.OWNER


class IsTenantOwnerOrAdmin(BasePermission):
    """Allows access to tenant owners or administrative users of the company."""

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.user.is_superuser:
            return True
        return request.user.role in [UserRole.OWNER, UserRole.ADMIN]


class IsTenantOwnerOrSystemAdmin(BasePermission):
    """Allows access to tenant owners or platform superusers."""

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        return request.user.is_superuser or request.user.role == UserRole.OWNER
