import sys
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Sum
from apps.tenants.models.tenant import Tenant
from apps.core.signals.media import TRACKED_STORAGE_MODELS
from django.apps import apps as django_apps

class Command(BaseCommand):
    help = "Recalculates and synchronizes storage usage for all tenants based on physical file sizes."

    def add_arguments(self, parser):
        parser.add_argument(
            "--tenant-id",
            type=str,
            help="Specific tenant ID to audit. If omitted, all tenants are audited.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what changes would be made without actually updating the database.",
        )

    def handle(self, *args, **options):
        tenant_id = options.get("tenant_id")
        dry_run = options.get("dry_run")

        tenants = Tenant.objects.all()
        if tenant_id:
            tenants = tenants.filter(id=tenant_id)

        if not tenants.exists():
            self.stdout.write(self.style.WARNING("No tenants matching criteria found."))
            return

        self.stdout.write(self.style.MIGRATE_HEADING(f"Starting Storage Audit (Dry Run: {dry_run})"))

        for tenant in tenants:
            self.stdout.write(f"Auditing Tenant: {tenant.name} ({tenant.subdomain})")
            
            total_bytes = 0
            
            # Iterate over all tracked models
            for model_name, fields in TRACKED_STORAGE_MODELS.items():
                model = self.get_model_class(model_name)
                if not model:
                    self.stdout.write(self.style.ERROR(f"  - Could not find model: {model_name}"))
                    continue

                # Filter by tenant
                # Note: We need to handle related fields like product__tenant for ProductImage
                queryset = model.objects.filter(is_deleted=False)
                
                # Check how to filter this specific model by tenant
                if hasattr(model, "tenant"):
                    queryset = queryset.filter(tenant=tenant)
                elif model_name == "ProductImage":
                    queryset = queryset.filter(product__tenant=tenant)
                else:
                    self.stdout.write(self.style.WARNING(f"  - Skipping {model_name}: No direct tenant relation found."))
                    continue

                model_total = 0
                for instance in queryset:
                    for field_name in fields:
                        file_field = getattr(instance, field_name)
                        if file_field and hasattr(file_field, "size"):
                            try:
                                model_total += file_field.size
                            except (OSError, ValueError):
                                pass
                
                self.stdout.write(f"  - {model_name}: {model_total} bytes")
                total_bytes += model_total

            old_bytes = tenant.storage_used_bytes
            delta = total_bytes - old_bytes

            if delta == 0:
                self.stdout.write(self.style.SUCCESS(f"  => OK: Usage matches ({total_bytes} bytes)"))
            else:
                style = self.style.WARNING if not dry_run else self.style.NOTICE
                self.stdout.write(style(f"  => DRIFT DETECTED: DB says {old_bytes}, Actual is {total_bytes} (Delta: {delta})"))
                
                if not dry_run:
                    tenant.storage_used_bytes = total_bytes
                    tenant.save(update_fields=["storage_used_bytes"])
                    self.stdout.write(self.style.SUCCESS(f"  => FIXED: Updated {tenant.name} storage usage."))

        self.stdout.write(self.style.MIGRATE_LABEL("Audit Complete."))

    def get_model_class(self, model_name):
        """Helper to find model class across all apps."""
        for app_config in django_apps.get_app_configs():
            try:
                model = app_config.get_model(model_name)
                return model
            except LookupError:
                continue
        return None
