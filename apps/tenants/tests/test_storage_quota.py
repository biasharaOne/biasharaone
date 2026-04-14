import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import ValidationError
from apps.tenants.models.tenant import Tenant
from apps.products.models.image import ProductImage
from apps.invoices.models import Invoice
from apps.invoices.services import InvoiceService
from apps.sales.models import Sale
from apps.billing.models.subscription import SubscriptionPlan, Subscription
from django.utils import timezone
from django.contrib.contenttypes.models import ContentType
import io

@pytest.mark.django_db
class TestStorageQuota:
    def setup_method(self):
        # Create a tenant with a plan
        self.plan, _ = SubscriptionPlan.objects.update_or_create(
            slug="basic",
            defaults={
                "name": "Basic",
                "max_storage_mb": 1,  # 1MB limit
                "max_products": 10,
                "max_staff": 2,
                "allow_images": True
            }
        )
        import uuid
        self.subdomain = f"testshop-{uuid.uuid4().hex[:8]}"
        self.tenant = Tenant.objects.create(
            subdomain=self.subdomain,
            name="Test Shop"
        )
        self.subscription, _ = Subscription.objects.update_or_create(
            tenant=self.tenant,
            defaults={
                "plan": self.plan,
                "status": "ACTIVE",
                "start_date": timezone.now()
            }
        )
        self.tenant.refresh_from_db()
        
        # Helper for creating 500KB file
        self.small_file = SimpleUploadedFile(
            "small.jpg",
            b"0" * (500 * 1024),
            content_type="image/jpeg"
        )
        # Helper for creating 1.5MB file
        self.large_file = SimpleUploadedFile(
            "large.jpg",
            b"0" * (1500 * 1024),
            content_type="image/jpeg"
        )

    def test_product_image_quota_tracking(self):
        """Verify storage_used_bytes increases when ProductImage is saved."""
        from apps.products.models.product import Product
        product = Product.objects.create(tenant=self.tenant, name="Test Product")
        
        initial_usage = self.tenant.storage_used_bytes
        
        img = ProductImage.objects.create(
            product=product,
            image=self.small_file
        )
        
        self.tenant.refresh_from_db()
        assert self.tenant.storage_used_bytes > initial_usage
        assert self.tenant.storage_used_bytes == img.image.size
        
        # Check path siloing
        assert img.image.name.startswith(f"tenant_{self.tenant.id}/productimages/")

    def test_quota_exceeded_blocking(self):
        """Verify upload is blocked if it exceeds max_storage_mb."""
        from apps.products.models.product import Product
        product = Product.objects.create(tenant=self.tenant, name="Fail Product")
        
        # 1.5MB should fail on 1MB plan
        with pytest.raises(ValidationError) as excinfo:
            ProductImage.objects.create(
                product=product,
                image=self.large_file
            )
        assert "Storage limit reached" in str(excinfo.value)

    def test_invoice_quota_tracking(self):
        """Verify Invoices (now FileFields) are tracked against quota."""
        from unittest.mock import patch
        from apps.invoices.generators import PDFInvoiceGenerator
        
        with patch.object(PDFInvoiceGenerator, "generate", return_value=b"fake pdf content"):
            # Create a mock sale
            sale = Sale.objects.create(tenant=self.tenant, total_amount=100)
            
            initial_usage = self.tenant.storage_used_bytes
            
            # Generation should trigger siloing and quota
            invoice = InvoiceService.generate_invoice(sale)
            
            self.tenant.refresh_from_db()
            assert self.tenant.storage_used_bytes > initial_usage
            assert self.tenant.storage_used_bytes == invoice.file.size
            
            # Check path siloing
            assert invoice.file.name.startswith(f"tenant_{self.tenant.id}/invoices/")
        
        self.tenant.refresh_from_db()
        assert self.tenant.storage_used_bytes > initial_usage
        assert self.tenant.storage_used_bytes == invoice.file.size
        
        # Check path siloing
        assert invoice.file.name.startswith(f"tenant_{self.tenant.id}/invoices/")

    def test_usage_recovery_on_delete(self):
        """Verify storage_used_bytes decreases on deletion."""
        from apps.products.models.product import Product
        product = Product.objects.create(tenant=self.tenant, name="Del Product")
        img = ProductImage.objects.create(product=product, image=self.small_file)
        
        self.tenant.refresh_from_db()
        mid_usage = self.tenant.storage_used_bytes
        
        img.delete()
        
        self.tenant.refresh_from_db()
        assert self.tenant.storage_used_bytes < mid_usage
        assert self.tenant.storage_used_bytes == 0
