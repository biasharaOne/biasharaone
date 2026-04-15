import logging
from typing import Any, Optional

from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):  # noqa: C901
    """
    Global exception format handler for the API platform.
    Converts all Django/DRF errors into a strict JSON contract.
    """
    # Call REST framework's default exception handler first to get the standard error response.
    response = exception_handler(exc, context)

    # Convert implicit Django ValidationErrors into DRF ValidationErrors
    if isinstance(exc, DjangoValidationError):
        if hasattr(exc, "message_dict"):
            exc = DRFValidationError(detail=exc.message_dict)
        else:
            exc = DRFValidationError(detail={"non_field_errors": exc.messages})
        response = exception_handler(exc, context)

    # Handled exceptions (4xx or explicit 5xx from DRF)
    if response is not None:
        custom_data: dict[str, Any] = {
            "success": False,
            "code": getattr(exc, "default_code", "error"),
            "message": "An error occurred.",
            "details": {},
        }

        # Structure standardized messages based on exact HTTP status codes
        if response.status_code == status.HTTP_400_BAD_REQUEST:
            custom_data["code"] = "validation_error"
            custom_data["message"] = "Invalid payload provided."
            custom_data["details"] = response.data
        elif response.status_code == status.HTTP_401_UNAUTHORIZED:
            custom_data["code"] = "authentication_failed"
            custom_data["message"] = "Authentication credentials were not provided or are invalid."
            custom_data["details"] = response.data
        elif response.status_code == status.HTTP_403_FORBIDDEN:
            custom_data["code"] = "permission_denied"
            custom_data["message"] = "You do not have permission to perform this action."
            if "detail" in response.data:
                custom_data["details"] = {"reason": response.data["detail"]}
        elif response.status_code == status.HTTP_404_NOT_FOUND:
            custom_data["code"] = "not_found"
            custom_data["message"] = "The requested resource was not found."

        # If it's a generic exception that specifies a detail string, bubble it up.
        if hasattr(exc, "detail") and isinstance(exc.detail, str):
            custom_data["message"] = exc.detail

        response.data = custom_data

    # Unhandled exceptions (500 Server Error) bubbling up from Views
    else:
        logger.exception("Unhandled Exception Caught by Global API Handler")
        message = "A critical server error occurred."
        details = "Internal Server Error"

        # Only leak stack traces into the API payload in non-production environments
        if settings.DEBUG:
            details = str(exc)

        data = {
            "success": False,
            "code": "server_error",
            "message": message,
            "details": {"system": details},
        }
        return Response(data, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    return response
