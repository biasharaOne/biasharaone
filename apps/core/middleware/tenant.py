import threading
from django.utils.deprecation import MiddlewareMixin
from apps.tenants.models.tenant import Tenant

_thread_locals = threading.local()

def get_current_tenant():
    """Retrieve the current tenant ID from thread-local storage."""
    return getattr(_thread_locals, "tenant_id", None)

def set_current_tenant(tenant_id):
    """Store the current tenant ID in thread-local storage."""
    setattr(_thread_locals, "tenant_id", tenant_id)

class TenantMiddleware(MiddlewareMixin):
    """
    Middleware to extract the contextual tenant ID globally. 
    Execution Priority:
    1. X-Tenant-ID Request Header
    2. Request URL Subdomain (e.g. tenant-a.boutika.com)
    """
    def process_request(self, request):
        # Priority 1: Direct Header Bypass
        tenant_id = request.headers.get("X-Tenant-ID")

        # Priority 2: Subdomain Engine
        if not tenant_id:
            host = request.get_host().split(':')[0]
            parts = host.split('.')
            # Assuming first subset is the subdomain (i.e. ['subdomain', 'localhost'])
            if len(parts) >= 2:
                subdomain_candidate = parts[0]
                
                # Protect specific endpoints avoiding useless DB queries
                if subdomain_candidate not in ["www", "api", "localhost", "127"]:
                    tenant_obj = Tenant.objects.filter(subdomain=subdomain_candidate).first()
                    if tenant_obj:
                        tenant_id = tenant_obj.id

        if tenant_id:
            set_current_tenant(tenant_id)
            request.tenant_id = tenant_id
        else:
            request.tenant_id = None

    def process_response(self, request, response):
        """Clean up thread-local storage after the request is finished."""
        if hasattr(_thread_locals, "tenant_id"):
            del _thread_locals.tenant_id
        return response
