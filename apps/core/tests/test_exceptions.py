import pytest
from rest_framework import status
from rest_framework.test import APIClient
from django.urls import path
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError

# Create isolated test endpoints exactly for testing the exception handler
class Force500View(APIView):
    authentication_classes = []
    permission_classes = []
    def get(self, request):
        raise ValueError("Simulated mathematical failure")

class Force400View(APIView):
    authentication_classes = []
    permission_classes = []
    def post(self, request):
        raise ValidationError({"email": ["Email already formatted incorrectly."]})

urlpatterns = [
    path('test-500/', Force500View.as_view()),
    path('test-400/', Force400View.as_view()),
]

@pytest.mark.urls(__name__)
class TestGlobalExceptionHandler:
    def test_global_400_validation_error_format(self):
        client = APIClient()
        response = client.post('/test-400/')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        data = response.json()
        assert data["success"] is False
        assert data["code"] == "validation_error"
        assert data["message"] == "Invalid payload provided."
        assert "email" in data["details"]
        assert data["details"]["email"][0] == "Email already formatted incorrectly."

    def test_global_500_system_error_format(self):
        client = APIClient()
        response = client.get('/test-500/')
        
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        data = response.json()
        assert data["success"] is False
        assert data["code"] == "server_error"
        assert data["message"] == "A critical server error occurred."
        assert "system" in data["details"]
        # Because we run tests dynamically, error detail depends on DEBUG=True/False
