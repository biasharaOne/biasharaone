import pytest
from apps.products.models import Product, Category, ProductVariant

@pytest.mark.django_db
class TestManagers:
    def test_tenant_isolation_at_manager_level(self, tenant_a, tenant_b):
        # Create categories for both tenants
        Category.objects.create(tenant=tenant_a, name="Cat A")
        Category.objects.create(tenant=tenant_b, name="Cat B")
        
        # Test default manager filtering (it shouldn't filter by itself without a filter call, 
        # but the utility method should work)
        assert Category.objects.all().count() == 2
        
        # Test filter_by_tenant
        assert Category.objects.filter_by_tenant(tenant_a.id).count() == 1
        assert Category.objects.filter_by_tenant(tenant_a.id).first().name == "Cat A"

    def test_soft_delete_manager(self, tenant_a):
        cat = Category.objects.create(tenant=tenant_a, name="Soft Deleted Cat")
        
        # Normal delete (Soft)
        cat.delete()
        
        # Default manager should NOT return it
        assert Category.objects.count() == 0
        
        # with_deleted() should return it
        assert Category.objects.with_deleted().count() == 1
        
        # only_deleted() should return it
        assert Category.objects.only_deleted().count() == 1

    def test_variant_tenant_isolation(self, tenant_a, tenant_b, category, owner_a):
        # owner_a is linked to tenant_a
        # Let's create specific products
        prod_a = Product.objects.create(tenant=tenant_a, name="Prod A", category=category)
        
        # Create a product for tenant_b
        prod_b = Product.objects.create(tenant=tenant_b, name="Prod B")
        
        ProductVariant.objects.create(product=prod_a, sku="SKU-A", price=10)
        ProductVariant.objects.create(product=prod_b, sku="SKU-B", price=20)
        
        # Variant manager filter_by_tenant (via product)
        assert ProductVariant.objects.filter_by_tenant(tenant_a.id).count() == 1
        assert ProductVariant.objects.filter_by_tenant(tenant_a.id).first().sku == "SKU-A"
