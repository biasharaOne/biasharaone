import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from apps.billing.models.subscription import Subscription
from apps.billing.models.subscription import SubscriptionPlan
from apps.products.models.image import ProductImage
from apps.products.models.product import Product
from apps.tenants.models.tenant import Tenant


class StorageQuotaTestCase(TestCase):
    def setUp(self):
        # Create a plan with a small limit (1 MB)
        self.plan = SubscriptionPlan.objects.create(
            name="Test Plan",
            slug="test-plan",
            max_storage_mb=1,
            allow_images=True,
        )
        self.tenant = Tenant.objects.create(name="Storage Test Tenant", subdomain="storage-test")
        # The auto_enroll_tenant signal may have already created a Subscription.
        # Use get_or_create + update to avoid the unique constraint on tenant_id.
        self.subscription, _ = Subscription.objects.get_or_create(
            tenant=self.tenant,
            defaults={"plan": self.plan, "status": "active"},
        )
        if self.subscription.plan != self.plan:
            self.subscription.plan = self.plan
            self.subscription.save(update_fields=["plan"])

    def test_storage_increment_on_upload(self):
        """Test that uploading an image increases storage_used_bytes."""
        product = Product.objects.create(tenant=self.tenant, name="Test Product")

        # 10 KB file
        small_file = SimpleUploadedFile("test.jpg", b"x" * 10240, content_type="image/jpeg")
        product_image = ProductImage.objects.create(product=product, image=small_file)

        self.tenant.refresh_from_db()
        assert self.tenant.storage_used_bytes == 10240

        # Verify path
        assert product_image.image.name.startswith(f"tenant_{self.tenant.id}/productimages/")

    def test_storage_decrement_on_delete(self):
        """Test that deleting an image decreases storage_used_bytes."""
        product = Product.objects.create(tenant=self.tenant, name="Test Product")
        small_file = SimpleUploadedFile("test.jpg", b"x" * 10240, content_type="image/jpeg")
        product_image = ProductImage.objects.create(product=product, image=small_file)

        self.tenant.refresh_from_db()
        assert self.tenant.storage_used_bytes == 10240

        product_image.delete()
        self.tenant.refresh_from_db()
        assert self.tenant.storage_used_bytes == 0

    def test_quota_enforcement(self):
        """Test that exceeding the quota raises ValidationError."""
        product = Product.objects.create(tenant=self.tenant, name="Test Product")

        self.tenant.refresh_from_db()
        # 1.1 MB file (Limit is 1 MB)
        large_file = SimpleUploadedFile("large.jpg", b"x" * (1100 * 1024), content_type="image/jpeg")

        with pytest.raises(ValidationError) as cm:
            ProductImage.objects.create(product=product, image=large_file)

        assert "Storage limit reached" in str(cm.value)

        self.tenant.refresh_from_db()
        assert self.tenant.storage_used_bytes == 0
