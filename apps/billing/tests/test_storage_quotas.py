import os
from django.test import TransactionTestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import ValidationError

from apps.tenants.models.tenant import Tenant
from apps.billing.models.subscription import Subscription, SubscriptionPlan
from apps.products.models.product import Product
from apps.products.models.image import ProductImage

class StorageQuotaTestCase(TransactionTestCase):
    def setUp(self):
        # Create a plan with a small limit (1 MB)
        self.plan = SubscriptionPlan.objects.create(
            name="Test Plan",
            slug="test-plan",
            max_storage_mb=1,
            allow_images=True
        )
        self.tenant = Tenant.objects.create(name="Storage Test Tenant", subdomain="storage-test")
        self.subscription = Subscription.objects.create(
            tenant=self.tenant,
            plan=self.plan,
            status="active"
        )
        
    def test_storage_increment_on_upload(self):
        """Test that uploading an image increases storage_used_bytes."""
        product = Product.objects.create(tenant=self.tenant, name="Test Product")
        
        # 10 KB file
        small_file = SimpleUploadedFile("test.jpg", b"x" * 10240, content_type="image/jpeg")
        product_image = ProductImage.objects.create(product=product, image=small_file)
        
        self.tenant.refresh_from_db()
        self.assertEqual(self.tenant.storage_used_bytes, 10240)
        
        # Verify path
        self.assertTrue(product_image.image.name.startswith(f"tenant_{self.tenant.id}/productimages/"))
        
    def test_storage_decrement_on_delete(self):
        """Test that deleting an image decreases storage_used_bytes."""
        product = Product.objects.create(tenant=self.tenant, name="Test Product")
        small_file = SimpleUploadedFile("test.jpg", b"x" * 10240, content_type="image/jpeg")
        product_image = ProductImage.objects.create(product=product, image=small_file)
        
        self.tenant.refresh_from_db()
        self.assertEqual(self.tenant.storage_used_bytes, 10240)
        
        product_image.delete()
        self.tenant.refresh_from_db()
        self.assertEqual(self.tenant.storage_used_bytes, 0)

    def test_quota_enforcement(self):
        """Test that exceeding the quota raises ValidationError."""
        product = Product.objects.create(tenant=self.tenant, name="Test Product")
        
        # 1.1 MB file (Limit is 1 MB)
        large_file = SimpleUploadedFile("large.jpg", b"x" * (1100 * 1024), content_type="image/jpeg")
        
        with self.assertRaises(ValidationError) as cm:
            ProductImage.objects.create(product=product, image=large_file)
        
        self.assertIn("Storage limit reached", str(cm.exception))
        
        self.tenant.refresh_from_db()
        self.assertEqual(self.tenant.storage_used_bytes, 0)
