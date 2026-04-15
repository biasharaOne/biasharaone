import io
import json
import zipfile

from django.utils import timezone

from apps.customers.models import Customer
from apps.customers.models import DebtRecord
from apps.invoices.models import Invoice
from apps.payments.models import Payment
from apps.products.models import Category
from apps.products.models import Product
from apps.products.models import ProductVariant
from apps.sales.models import Sale
from apps.sales.models import SaleItem


class TenantBackupService:
    """
    Service for generating a full data export of a tenant's organization.
    Complies with data portability requirements.
    """

    @staticmethod
    def generate_full_tenant_export(tenant):
        """
        Creates a ZIP archive containing all tenant data in JSON formats.
        """
        zip_buffer = io.BytesIO()

        with zipfile.ZipFile(zip_buffer, "a", zipfile.ZIP_DEFLATED, allowZip64=False) as zip_file:
            # 1. Product Data
            zip_file.writestr(
                "products.json",
                TenantBackupService._serialize_queryset(
                    Product.objects.filter(tenant=tenant),
                ),
            )
            zip_file.writestr(
                "variants.json",
                TenantBackupService._serialize_queryset(
                    ProductVariant.objects.filter(product__tenant=tenant),
                ),
            )
            zip_file.writestr(
                "categories.json",
                TenantBackupService._serialize_queryset(
                    Category.objects.filter(tenant=tenant),
                ),
            )

            # 2. Sales & Customers
            zip_file.writestr(
                "customers.json",
                TenantBackupService._serialize_queryset(
                    Customer.objects.filter(tenant=tenant),
                ),
            )
            zip_file.writestr(
                "sales.json",
                TenantBackupService._serialize_queryset(
                    Sale.objects.filter(tenant=tenant),
                ),
            )
            zip_file.writestr(
                "sales_items.json",
                TenantBackupService._serialize_queryset(
                    SaleItem.objects.filter(sale__tenant=tenant),
                ),
            )

            # 3. Financials
            zip_file.writestr(
                "invoices.json",
                TenantBackupService._serialize_queryset(
                    Invoice.objects.filter(tenant=tenant),
                ),
            )
            zip_file.writestr(
                "payments.json",
                TenantBackupService._serialize_queryset(
                    Payment.objects.filter(tenant=tenant),
                ),
            )
            zip_file.writestr(
                "debts.json",
                TenantBackupService._serialize_queryset(
                    DebtRecord.objects.filter(tenant=tenant),
                ),
            )

            # 4. Manifest / Metadata
            manifest = {
                "tenant_name": tenant.name,
                "subdomain": tenant.subdomain,
                "exported_at": timezone.now().isoformat(),
                "version": "1.0",
                "contents": [
                    "products.json",
                    "variants.json",
                    "categories.json",
                    "customers.json",
                    "sales.json",
                    "sales_items.json",
                    "invoices.json",
                    "payments.json",
                    "debts.json",
                ],
            }
            zip_file.writestr("manifest.json", json.dumps(manifest, indent=4))

        zip_buffer.seek(0)
        return zip_buffer.getvalue()

    @staticmethod
    def _serialize_queryset(queryset):
        """Helper to convert a queryset to a JSON string."""
        from django.core.serializers import serialize

        return serialize("json", queryset)
