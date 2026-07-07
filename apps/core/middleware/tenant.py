import logging
import threading

from django.core.cache import cache
from django.http import JsonResponse
from django.utils.deprecation import MiddlewareMixin

from apps.tenants.models.tenant import Tenant

logger = logging.getLogger(__name__)
_thread_locals = threading.local()


def get_current_tenant():
    """Retrieve the current tenant ID from thread-local storage."""
    return getattr(_thread_locals, "tenant_id", None)


def set_current_tenant(tenant_id):
    """Store the current tenant ID in thread-local storage."""
    _thread_locals.tenant_id = tenant_id


class TenantMiddleware(MiddlewareMixin):
    """
    Middleware to extract the contextual tenant ID globally.
    Execution Priority:
    1. X-Tenant-ID Request Header
    2. Request URL Subdomain (e.g. tenant-a.biashara.com)
    """

    def process_request(self, request):
        # Priority 1: Direct Header Bypass
        tenant_id = request.headers.get("X-Tenant-ID")

        # Priority 2: Subdomain Engine
        if not tenant_id:
            host = request.get_host().split(":")[0]
            parts = host.split(".")
            # Assuming first subset is the subdomain (i.e. ['subdomain', 'localhost'])
            if len(parts) >= 2:
                subdomain_candidate = parts[0]

                # Protect specific endpoints avoiding useless DB queries
                if subdomain_candidate not in ["www", "api", "localhost", "127"]:
                    cache_key = f"tenant_subdomain:{subdomain_candidate}"
                    tenant_id = cache.get(cache_key)

                    if tenant_id is None:
                        tenant_obj = Tenant.objects.filter(subdomain=subdomain_candidate).only("id").first()
                        if tenant_obj:
                            tenant_id = str(tenant_obj.id)
                            cache.set(cache_key, tenant_id, timeout=60 * 60 * 24)  # 24 hours
                        else:
                            # Negative caching: cache missing tenants for 5 mins to prevent DB hammering
                            cache.set(cache_key, "NONE", timeout=60 * 5)
                            tenant_id = None
                    elif tenant_id == "NONE":
                        tenant_id = None

        if tenant_id:
            set_current_tenant(tenant_id)
            request.tenant_id = tenant_id

            # Lifecycle Enforcement
            # We fetch the full tenant here or from cache to check suspension
            cache_key_status = f"tenant_status:{tenant_id}"
            status_data = cache.get(cache_key_status)

            if not status_data:
                tenant_obj = Tenant.objects.filter(id=tenant_id).first()
                if tenant_obj:
                    is_ok, code, msg = tenant_obj.check_status()
                    status_data = {"is_ok": is_ok, "code": code, "msg": str(msg)}
                    cache.set(cache_key_status, status_data, timeout=60 * 10)  # 10 mins cache
                else:
                    status_data = {"is_ok": False, "code": "TENANT_NOT_FOUND", "msg": "Tenant not found."}

            if not status_data["is_ok"]:
                # Block the request with a structured error
                logger.warning(
                    f"TenantMiddleware blocking request for tenant_id {tenant_id}: {status_data['code']} - {status_data['msg']}",
                )

                return JsonResponse(
                    {
                        "success": False,
                        "error": {
                            "code": status_data["code"],
                            "message": status_data["msg"],
                        },
                    },
                    status=403 if status_data["code"] != "TENANT_SUSPENDED" else 402,
                )  # 402 Payment Required for suspension

        else:
            request.tenant_id = None
        return None

    def process_response(self, request, response):
        """Clean up thread-local storage after the request is finished."""
        if hasattr(_thread_locals, "tenant_id"):
            del _thread_locals.tenant_id
        return response
