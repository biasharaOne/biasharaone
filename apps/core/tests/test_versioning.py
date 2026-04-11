import pytest
from rest_framework import status
from rest_framework.test import APIClient
from django.urls import reverse
from apps.users.tests.factories import UserFactory

@pytest.mark.django_db
class TestAPIVersioning:
    def test_v1_is_accepted(self, db):
        client = APIClient()
        user = UserFactory()
        client.force_authenticate(user=user)
        
        # Test a standard v1 endpoint
        url = reverse("api:users:user-list", kwargs={"version": "v1"})
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK

    def test_v2_is_rejected(self, db):
        client = APIClient()
        user = UserFactory()
        client.force_authenticate(user=user)
        
        # Test an invalid version
        url = "/api/v2/users/"
        response = client.get(url)
        
        # URLPathVersioning should raise NotAcceptable (406) or 404 if router rejects earlier
        assert response.status_code in [status.HTTP_406_NOT_ACCEPTABLE, status.HTTP_404_NOT_FOUND]
