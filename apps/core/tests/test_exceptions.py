import pytest
from rest_framework import status
from rest_framework.exceptions import ValidationError
from apps.core.exceptions import custom_exception_handler

# Direct execution of Custom Exceptions via unit tests bypassing urls routing
@pytest.mark.django_db
class TestGlobalExceptionHandler:
    def test_global_400_validation_error_format(self, rf):
        # Test direct mapping
        exc = ValidationError({"email": ["Email formatted incorrectly."]})
        context = {"view": None}
        response = custom_exception_handler(exc, context)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        data = response.data
        assert data["success"] is False
        assert data["code"] == "validation_error"
        assert data["message"] == "Invalid payload provided."
        assert "email" in data["details"]

    def test_global_500_system_error_format(self, rf):
        exc = Exception("Critical Server Error")
        context = {"view": None}
        response = custom_exception_handler(exc, context)
        
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        data = response.data
        assert data["success"] is False
        assert data["code"] == "server_error"
        assert "A critical server error occurred" in data["message"]
