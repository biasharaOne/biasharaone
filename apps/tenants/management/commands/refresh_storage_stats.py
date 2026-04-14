from django.core.management.base import BaseCommand
from django.db.models import Sum
from apps.tenants.models.tenant import Tenant
from apps.tenants.models.profile import TenantBusinessProfile
from apps.products.models.image import ProductImage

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
                try:
                    total_bytes += profile.logo.size
                except (OSError, ValueError):
                    pass
            
            # 2. Check ProductImages
            # We filter by product__tenant to be safe
            images = ProductImage.objects.filter(product__tenant=tenant)
            for img in images:
                if img.image:
                    try:
                        total_bytes += img.image.size
                    except (OSError, ValueError):
                        pass
            
            # Update tenant
            tenant.storage_used_bytes = total_bytes
            tenant.save(update_fields=["storage_used_bytes"])
            
            self.stdout.write(
                self.style.SUCCESS(
                    f"Updated {tenant.name}: {total_bytes / (1024*1024):.2f} MB used."
                )
            )
        
        self.stdout.write(self.style.SUCCESS("Storage stats refresh complete."))
