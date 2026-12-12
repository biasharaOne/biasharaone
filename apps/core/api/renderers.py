from rest_framework.renderers import JSONRenderer


class CentralResponseRenderer(JSONRenderer):
    """
    Wraps all successful API responses in a central standard JSON envelope.
    {"success": True, "code": "success", "data": ... }
    """

    def render(self, data, accepted_media_type=None, renderer_context=None):
        response = renderer_context.get("response") if renderer_context else None

        # Ensure we only wrap successful responses.
        # Error responses are already wrapped by custom_exception_handler.
        if response and 200 <= response.status_code < 300:
            # Avoid double wrapping if custom_exception_handler fired or already wrapped manually
            if isinstance(data, dict) and "success" in data and "code" in data:
                pass
            else:
                data = {
                    "success": True,
                    "code": "success",
                    "data": data,
                }

        return super().render(data, accepted_media_type, renderer_context)
