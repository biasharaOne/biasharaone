import pytest
from apps.tenants.tests.factories import TenantFactory
from apps.billing.models import Subscription, SubscriptionPlan

@pytest.mark.django_db
class TestBillingSignals:
    
    def test_auto_enroll_new_tenant(self, bootstrap_billing_plans):
        # The bootstrap fixture ensures plans exist in the DB
        bootstrap_billing_plans
        
        # When a new tenant is created via Factory (which leads to Tenant.save())
        tenant = TenantFactory()
        
        # It should have a subscription automatically created by the signal
        # apps.tenants.signals.auto_enroll_tenant
        assert hasattr(tenant, "subscription")
        assert tenant.subscription.plan.slug == "free"
        assert tenant.subscription.status == "ACTIVE"
