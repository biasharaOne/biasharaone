import threading
from django.utils.deprecation import MiddlewareMixin

_thread_locals = threading.local()

def get_current_tenant():
    """Retrieve the current tenant ID from thread-local storage."""
    return getattr(_thread_locals, "tenant_id", None)

def set_current_tenant(tenant_id):
    """Store the current tenant ID in thread-local storage."""
    setattr(_thread_locals, "tenant_id", tenant_id)

class TenantMiddleware(MiddlewareMixin):
    """
    Middleware to extract the tenant ID from the request header 
    and store it in thread-local storage for global access.
    """
    def process_request(self, request):
        tenant_id = request.headers.get("X-Tenant-ID")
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
