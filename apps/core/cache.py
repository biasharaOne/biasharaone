import hashlib
import json
from functools import wraps

from django.core.cache import cache
from django.views.decorators.cache import cache_page


class BiasharaCacheService:
    """
    Centralized service for managing tenant-scoped caching.
    Ensures safe key generation and easy invalidation.
    """

    @staticmethod
    def make_tenant_key(tenant_id, resource_name, **params):
        """
        Generates a deterministic, tenant-prefixed cache key.
        Example: tenant:uuid:products:list:hash
        """
        # Serialize and hash params to keep the key length manageable
        param_str = json.dumps(params, sort_keys=True)
        param_hash = hashlib.sha256(param_str.encode()).hexdigest()[:16]
        return f"tenant:{tenant_id}:{resource_name}:{param_hash}"

    @staticmethod
    def clear_tenant_cache(tenant_id, resource_name=None):
        """
        Invalidates cache for a specific tenant.
        If resource_name is provided, only that resource is cleared.
        Uses Redis 'KEYS' or similar scan pattern.
        """
        if hasattr(cache, "delete_pattern"):
            # django-redis specific method
            pattern = f"tenant:{tenant_id}:*"
            if resource_name:
                pattern = f"tenant:{tenant_id}:{resource_name}:*"
            cache.delete_pattern(pattern)
        else:
            # Fallback for other cache backends (less efficient)
            # CAUTION: This is a placeholder as we know we use django-redis in production
            pass


def tenant_cache_key_constructor(view_instance, view_method, request, args, kwargs):
    """
    Custom key constructor for @cache_page to ensure tenant isolation.
    """
    tenant_id = getattr(request, "tenant_id", "global")
    path = request.get_full_path()
    return f"tenant:{tenant_id}:api:{path}"


def biashara_cache_page(timeout):
    """
    Tenant-aware cache_page decorator.
    Automatically prefixes the cache key with the current tenant ID.
    """

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            # Attempt to get tenant from request (header/subdomain)
            tenant_id = getattr(request, "tenant_id", None)

            # Fallback to authenticated user's tenant if request context is missing
            if not tenant_id and hasattr(request, "user") and getattr(request.user, "is_authenticated", False):
                tenant_id = getattr(request.user, "tenant_id", None)

            tenant_id = str(tenant_id) if tenant_id else "global"

            # Use a dynamic key_prefix to isolate caches per tenant and namespace by 'api'
            return cache_page(timeout, key_prefix=f"tenant:{tenant_id}:api")(view_func)(request, *args, **kwargs)

        return _wrapped_view

    return decorator


class PermissionCacheService:
    """
    Handles caching of user permission evaluations to reduce DB load.
    Active invalidation should clear these when roles change.
    """

    TTL = 60 * 10  # 10 minutes fallback TTL

    @staticmethod
    def get_key(user_id, perm_type, tenant_id=None):
        if tenant_id:
            return f"user:{user_id}:tenant:{tenant_id}:perm:{perm_type}"
        return f"user:{user_id}:perm:{perm_type}"

    @classmethod
    def get_permission(cls, user_id, perm_type, tenant_id=None):
        key = cls.get_key(user_id, perm_type, tenant_id)
        return cache.get(key)

    @classmethod
    def set_permission(cls, user_id, perm_type, has_perm, tenant_id=None):
        key = cls.get_key(user_id, perm_type, tenant_id)
        cache.set(key, has_perm, timeout=cls.TTL)

    @classmethod
    def invalidate_user_permissions(cls, user_id):
        """
        Invalidates all permission caches for a specific user.
        Uses redis delete_pattern to wipe all tenant and global perms for this user.
        """
        from django.core.cache import cache

        if hasattr(cache, "delete_pattern"):
            cache.delete_pattern(f"user:{user_id}:*perm:*")

    @classmethod
    def invalidate_tenant_permissions(cls, tenant_id):
        """
        Invalidates all permission caches for users within a specific tenant.
        """
        from django.core.cache import cache

        if hasattr(cache, "delete_pattern"):
            cache.delete_pattern(f"user:*:tenant:{tenant_id}:perm:*")
