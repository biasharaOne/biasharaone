import contextlib

from django.core.management.base import BaseCommand

from apps.products.models.image import ProductImage
from apps.tenants.models.tenant import Tenant


class Command(BaseCommand):
    help = "Recalculates storage_used_bytes for all tenants."

    def handle(self, *args, **options):
        self.stdout.write("Refreshing storage statistics for all tenants...")

        tenants = Tenant.objects.all()
        for tenant in tenants:
            total_bytes = 0

            # 1. Check TenantBusinessProfile (Logo)
            profile = getattr(tenant, "business_profile", None)
            if profile and profile.logo:
                with contextlib.suppress(OSError, ValueError):
                    total_bytes += profile.logo.size

            # 2. Check ProductImages
            # We filter by product__tenant to be safe
            images = ProductImage.objects.filter(product__tenant=tenant)
            for img in images:
                if img.image:
                    with contextlib.suppress(OSError, ValueError):
                        total_bytes += img.image.size

            # Update tenant
            tenant.storage_used_bytes = total_bytes
            tenant.save(update_fields=["storage_used_bytes"])

            self.stdout.write(
                self.style.SUCCESS(
                    f"Updated {tenant.name}: {total_bytes / (1024 * 1024):.2f} MB used.",
                ),
            )

        self.stdout.write(self.style.SUCCESS("Storage stats refresh complete."))
