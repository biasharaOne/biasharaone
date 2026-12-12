import json
import time

from django.utils.deprecation import MiddlewareMixin
from django_redis import get_redis_connection


class APIMonitoringMiddleware(MiddlewareMixin):
    """
    Middleware to track API KPIs: Latency, Status Codes, and Bandwidth.
    Pushes logs into a Redis Circular Buffer.
    """

    def process_request(self, request):
        if request.path.startswith("/api/"):
            request.start_time = time.time()
            # Estimate request body size from Content-Length without buffering multipart uploads
            try:
                request.bandwidth_in = int(request.META.get("CONTENT_LENGTH") or 0)
            except (TypeError, ValueError):
                request.bandwidth_in = 0

    def process_response(self, request, response):
        if request.path.startswith("/api/") and hasattr(request, "start_time"):
            latency_ms = int((time.time() - request.start_time) * 1000)

            # Estimate response body size
            bandwidth_out = len(response.content) if hasattr(response, "content") else 0

            # Get User / Tenant info safely
            user_id = None
            tenant_id = None
            if hasattr(request, "user") and request.user.is_authenticated:
                user_id = str(request.user.id)
                tenant_id = str(getattr(request.user, "tenant_id", "global"))

            log_entry = {
                "timestamp": time.time(),
                "method": request.method,
                "path": request.path,
                "status_code": response.status_code,
                "latency_ms": latency_ms,
                "bandwidth_in_bytes": request.bandwidth_in,
                "bandwidth_out_bytes": bandwidth_out,
                "user_id": user_id,
                "tenant_id": tenant_id,
            }

            try:
                redis_conn = get_redis_connection("default")
                # Push to list
                redis_conn.lpush("api_monitoring_logs", json.dumps(log_entry))
                # Trim list to last 10,000 entries to prevent memory growth
                redis_conn.ltrim("api_monitoring_logs", 0, 9999)
            except Exception:  # noqa: S110
                # Fail silently if Redis is down, we don't want to break the API
                pass

        return response
