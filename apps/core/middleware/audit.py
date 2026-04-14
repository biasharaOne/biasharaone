from django.utils.deprecation import MiddlewareMixin
from apps.core.context import set_audit_context

class AuditMiddleware(MiddlewareMixin):
    """
    Middleware to capture request metadata for global audit logging.
    Storing this in contextvars allows signals to access the current user
    even outside the request-response cycle (e.g., in post_save signals).
    """

    def process_request(self, request):
        user = None
        if hasattr(request, "user") and request.user.is_authenticated:
            user = request.user

        # Get IP address
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            ip_address = x_forwarded_for.split(",")[0].strip()
        else:
            ip_address = request.META.get("REMOTE_ADDR")

        user_agent = request.META.get("HTTP_USER_AGENT", "")[:500]

        # Set the context
        set_audit_context(
            user=user,
            ip_address=ip_address,
            user_agent=user_agent
        )

    def process_response(self, request, response):
        # We don't necessarily need to clear it as ContextVar is task-local
        # but it's good practice in some environments.
        return response
