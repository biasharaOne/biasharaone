import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.billing.models import Subscription
from apps.billing.models import SubscriptionPlan
from apps.users.tests.factories import UserFactory


@pytest.mark.django_db
class TestReportsAPI:
    def test_dashboard_summary_status(self):
        """Test that any user can see the dashboard summary."""
        # 1. Setup
        # Ensure plans exist
        # Always enforce restricted_capabilities — get_or_create silently skips existing plans
        SubscriptionPlan.objects.update_or_create(
            slug="free",
            defaults={"name": "Free", "features": {"restricted_capabilities": ["reports.financials.view"]}},
        )

        user = UserFactory(role="admin")
        client = APIClient()
        client.force_authenticate(user=user)

        # 2. Request
        url = reverse("api:reports:dashboard-summary", kwargs={"version": "v1"})
        response = client.get(url)

        # 3. Assert
        assert response.status_code == 200
        assert response.data["success"] is True
        assert "sales" in response.data["data"]

    def test_financial_reports_restricted_on_free_plan(self):
        """Test that financial reports are blocked on the Free plan."""
        # 1. Setup
        SubscriptionPlan.objects.get_or_create(
            slug="free",
            defaults={"name": "Free", "restricted_capabilities": ["reports.financials.view"]},
        )

        user = UserFactory(role="admin")  # Auto-enrolled in Free
        client = APIClient()
        client.force_authenticate(user=user)

        # 2. Request
        url = reverse("api:reports:dashboard-financials", kwargs={"version": "v1"})
        response = client.get(url)

        # 3. Assert (Should be 403 due to Quota/Capability restrictions)
        assert response.status_code == 403

    def test_financial_reports_allowed_on_pro_plan(self):
        """Test that financial reports are accessible on the Professional plan."""
        # 1. Setup
        user = UserFactory(role="admin")

        # Upgrade to Pro (ensure plan exists or use the right ID)
        pro_plan = SubscriptionPlan.objects.get_or_create(
            slug="professional",
            defaults={"name": "Professional", "restricted_capabilities": []},
        )[0]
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
