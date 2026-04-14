import pytest
from django.core.exceptions import ValidationError
from apps.tenants.tests.factories import TenantFactory
from apps.products.models import Product, ProductImage
from apps.billing.models import Subscription

@pytest.mark.django_db
class TestBillingQuotas:
    
    def test_product_limit_free_plan(self, bootstrap_billing_plans):
        free_plan, _ = bootstrap_billing_plans
        tenant = TenantFactory()
        
        # Ensure tenant is on Free plan
        Subscription.objects.update_or_create(
            tenant=tenant,
            defaults={"plan": free_plan, "status": "ACTIVE"}
        )
        
        # 1. Create up to the limit (50)
        # We'll mock the count for speed instead of creating 50 objects if possible,
        # but the signal checks current_count = tenant.products.count()
        # So we actually create them or mock the count()
        
        # Let's create 50 products rapidly
        products = [
            Product(tenant=tenant, name=f"Product {i}", slug=f"p-{i}")
            for i in range(50)
        ]
        Product.objects.bulk_create(products)
        
        assert tenant.products.count() == 50
        
        # 2. Try to create the 51st
        new_product = Product(tenant=tenant, name="Overflow", slug="overflow")
        with pytest.raises(ValidationError) as excinfo:
            new_product.save()
        
        assert "reached the limit of 50 products" in str(excinfo.value)

    def test_product_unlimited_pro_plan(self, bootstrap_billing_plans):
        _, pro_plan = bootstrap_billing_plans
        tenant = TenantFactory()
        
        Subscription.objects.update_or_create(
            tenant=tenant,
            defaults={"plan": pro_plan, "status": "ACTIVE"}
        )
        tenant.refresh_from_db()
        # Also clear cached relationship if needed, though refresh_from_db usually handles it in modern Django
        if hasattr(tenant, "subscription"):
            pass
        # Create 51 products
        products = [
            Product(tenant=tenant, name=f"Product {i}", slug=f"p-{i}")
            for i in range(51)
        ]
        Product.objects.bulk_create(products)
        
        assert tenant.products.count() == 51
        
        # Try to save one more normally
        new_product = Product(tenant=tenant, name="Normal Pro", slug="normal-pro")
        new_product.save() # Should NOT raise
        assert tenant.products.count() == 52

    def test_image_restriction_free_plan(self, bootstrap_billing_plans):
        free_plan, _ = bootstrap_billing_plans
        tenant = TenantFactory()
        
        Subscription.objects.update_or_create(
            tenant=tenant,
            defaults={"plan": free_plan, "status": "ACTIVE"}
        )
        
        product = Product.objects.create(tenant=tenant, name="Test Product", slug="test")
        
        # ProductImage targets Product (based on my previous view, though usually it's Variant)
        # Let's assume instance.product.tenant or instance.variant.product.tenant
        
        image = ProductImage(product=product, alt_text="Test")
        with pytest.raises(ValidationError) as excinfo:
            image.save()
            
        assert "does not allow product images" in str(excinfo.value)
        
    def test_staff_limit_free_plan(self, bootstrap_billing_plans):
        from apps.users.tests.factories import UserFactory
        from apps.users.models.choices import UserRole
        
        free_plan, _ = bootstrap_billing_plans
        tenant = TenantFactory()
        
        Subscription.objects.update_or_create(
            tenant=tenant,
            defaults={"plan": free_plan, "status": "ACTIVE"}
        )
        
        # 1. Create first staff (Owner is often first, but factories might vary)
        # Let's create 2 staff members
        from apps.tenants.models.tenant import Tenant
        
        UserFactory.create(tenant=tenant, role=UserRole.ADMIN)
        UserFactory.create(tenant=tenant, role=UserRole.STAFF)
        
        # Refresh and verify
        tenant = Tenant.objects.select_related("subscription__plan").get(id=tenant.id)
        assert tenant.users.exclude(role=UserRole.CUSTOMER).count() == 2
        assert tenant.subscription.plan.max_staff == 2
        
        # 2. Try to create 3rd staff via service check
        from apps.billing.services.quota_service import QuotaService
        
        with pytest.raises(ValidationError) as excinfo:
            QuotaService.check_staff_quota(tenant)
        
        assert "limit of 2 staff members" in str(excinfo.value)
            
        assert "limit of 2 staff members" in str(excinfo.value)
