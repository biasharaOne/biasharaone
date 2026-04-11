import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from apps.users.tests.factories import UserFactory
from apps.billing.models import Subscription

@pytest.mark.django_db
class TestReportsAPI:

    def test_summary_api_accessible_for_free_tenant(self, bootstrap_billing_plans):
        # 1. Setup
        bootstrap_billing_plans
        user = UserFactory(role="admin") # Auto-enrolled in Free
        client = APIClient()
        client.force_authenticate(user=user)
        
        # 2. Request
        url = reverse("api:reports:dashboard-summary", kwargs={"version": "v1"})
        response = client.get(url)
        
        # 3. Assert
        assert response.status_code == 200
        assert response.data["success"] is True
        assert "sales" in response.data["data"]

    def test_financials_api_forbidden_for_free_tenant(self, bootstrap_billing_plans):
        # 1. Setup
        bootstrap_billing_plans
        user = UserFactory(role="admin") # Auto-enrolled in Free
        client = APIClient()
        client.force_authenticate(user=user)
        
        # 2. Request
        url = reverse("api:reports:dashboard-financials", kwargs={"version": "v1"})
        response = client.get(url)
        
        # 3. Assert (Should be 403 due to HasCapabilityPermission + CapabilityMask)
        assert response.status_code == 403

    def test_financials_api_accessible_for_pro_tenant(self, bootstrap_billing_plans):
        # 1. Setup
        _, pro_plan = bootstrap_billing_plans
        user = UserFactory(role="admin")
        
        # Upgrade to Pro
        Subscription.objects.filter(tenant=user.tenant).update(plan=pro_plan)
        user.tenant.refresh_from_db()
        
        client = APIClient()
        client.force_authenticate(user=user)
        
        # 2. Request
        url = reverse("api:reports:dashboard-financials", kwargs={"version": "v1"})
        response = client.get(url)
        
        # 3. Assert
        assert response.status_code == 200
        assert "debt_aging" in response.data["data"]
