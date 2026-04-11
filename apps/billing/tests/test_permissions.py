import pytest
from apps.users.tests.factories import UserFactory
from apps.billing.models import Subscription

@pytest.mark.django_db
class TestBillingPermissions:
    
    def test_free_plan_capability_masking(self, bootstrap_billing_plans):
        free_plan, _ = bootstrap_billing_plans
        user = UserFactory() # Automatically creates a tenant and an enrollment in Free via signals
        
        # Verify the auto-enrollment worked and the plan is Free
        assert user.tenant.active_plan.slug == "free"
        
        # 'reports.financials.view' is restricted in 'free_plan'
        # Even if the role has it (ADMIN likely has it)
        # We need to make sure the user has ADMIN role for the test
        user.role = "admin" # assuming "admin" role exists in registry
        user.save()
        
        # Should be False due to Plan Mask
        assert user.has_capability("reports.financials.view") is False
        
        # Should be True if not in restricted_capabilities (e.g. reports.view)
        assert user.has_capability("reports.view") is True

    def test_pro_plan_full_capabilities(self, bootstrap_billing_plans):
        _, pro_plan = bootstrap_billing_plans
        user = UserFactory()
        
        # Upgrade to Pro
        Subscription.objects.filter(tenant=user.tenant).update(plan=pro_plan)
        user.tenant.refresh_from_db()
        if hasattr(user.tenant, "subscription"):
            pass
        user.role = "admin"
        user.save()
        
        # Should be True for everything allowed by role
        assert user.has_capability("reports.financials.view") is True
        assert user.has_capability("reports.export.view") is True
