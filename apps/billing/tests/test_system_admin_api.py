import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.billing.models.subscription import Subscription
from apps.billing.models.subscription import SubscriptionPlan
from apps.tenants.tests.factories import TenantFactory
from apps.users.tests.factories import UserFactory


@pytest.mark.django_db
class TestSystemBillingAPI:
    def setup_method(self):
        self.client = APIClient()
        self.super_user = UserFactory(is_superuser=True)
        self.regular_user = UserFactory(is_superuser=False)
        # Seed plans
        SubscriptionPlan.objects.get_or_create(
            slug="free",
            defaults={"name": "Free", "restricted_capabilities": ["reports.financials.view"]},
        )
        self.plan = SubscriptionPlan.objects.get_or_create(
            slug="test-plan",
            defaults={"name": "Test Plan", "price_monthly": 99.99},
        )[0]
        self.tenant = TenantFactory()
        # Update the auto-generated subscription (from signal)
        self.sub = self.tenant.subscription
        self.sub.plan = self.plan
        self.sub.save()

    def test_list_plans_as_system_admin(self):
        self.client.force_authenticate(user=self.super_user)
        url = reverse("api:billing:system-plans-list", kwargs={"version": "v1"})
        response = self.client.get(url)
        assert response.status_code == status.HTTP_200_OK
        # Handle pagination
        results = response.data["results"] if "results" in response.data else response.data
        assert len(results) >= 1

    def test_list_plans_forbidden_for_regular_user(self):
        self.client.force_authenticate(user=self.regular_user)
        url = reverse("api:billing:system-plans-list", kwargs={"version": "v1"})
        response = self.client.get(url)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_list_subscriptions_as_system_admin(self):
        self.client.force_authenticate(user=self.super_user)
        url = reverse("api:billing:system-subscriptions-list", kwargs={"version": "v1"})
        response = self.client.get(url)
        assert response.status_code == status.HTTP_200_OK
        # Check if the global overview shows the tenant's subscription
        results = response.data["results"] if "results" in response.data else response.data
        found = any(s["tenant"]["id"] == str(self.tenant.id) for s in results)
        assert found is True

    def test_cancel_subscription_via_system_admin(self):
        self.client.force_authenticate(user=self.super_user)
        url = reverse("api:billing:system-subscriptions-cancel", kwargs={"version": "v1", "pk": self.sub.pk})
        response = self.client.post(url)
        if response.status_code == 500:
            pass
        assert response.status_code == status.HTTP_200_OK
        self.sub.refresh_from_db()
        assert self.sub.status == Subscription.Status.CANCELED
