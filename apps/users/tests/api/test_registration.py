from django.urls import reverse
import pytest
from rest_framework import status
from rest_framework.test import APIClient
from apps.tenants.models.tenant import Tenant
from apps.users.models import User

pytestmark = pytest.mark.django_db

def test_tenant_api_registration_success():
    client = APIClient()
    payload = {
        "company_name": "Acme Corp Testing",
        "subdomain": "acmetest",
        "name": "Jane Admin",
        "email": "jane@acmetest.com",
        "password": "SecureTest1010!",
        "role": "owner"
    }
    url = reverse("api:users:tenant-register", kwargs={"version": "v1"})
    response = client.post(url, data=payload, format="json")
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    
    # 1. Tenant Validations
    assert data["tenant"]["subdomain"] == "acmetest"
    assert Tenant.objects.filter(subdomain="acmetest").exists()
    
    # 2. User Validations
    assert data["user"]["email"] == "jane@acmetest.com"
    assert data["user"]["role"] == "owner"
    user_qs = User.objects.filter(email="jane@acmetest.com")
    assert user_qs.exists()
    assert user_qs.first().tenant.subdomain == "acmetest"
    
    # 3. Secure Token Allocations
    assert "access" in data["tokens"]
    assert "refresh" in data["tokens"]


def test_tenant_registration_atomic_blocks_duplicates():
    """Prove the database actively blocks identical records firing Custom 400s cleanly protecting global integrity."""
    # Pre-configure an actively consumed platform domain
    Tenant.objects.create(name="Existing", subdomain="taken")
    
    client = APIClient()
    payload = {
        "company_name": "Fake Inc",
        "subdomain": "taken", # Explicit duplicate clash targeting custom validation
        "name": "Thief",
        "email": "thief@email.com",
        "password": "Password1!",
        "role": "customer"
    }
    url = reverse("api:users:tenant-register", kwargs={"version": "v1"})
    response = client.post(url, data=payload, format="json")
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    data = response.json()
    assert data["success"] is False
    assert data["code"] == "validation_error"
    assert "This subdomain is already taken" in str(data["details"])
    
    # Explicitly verify atomic rollback logic. No users should exist mathematically because the transaction failed!
    assert User.objects.filter(email="thief@email.com").exists() is False
