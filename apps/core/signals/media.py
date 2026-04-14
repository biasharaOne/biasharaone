from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver
from django.core.exceptions import ValidationError

from apps.billing.services.quota_service import QuotaService

# Models that have storage-tracked fields
TRACKED_STORAGE_MODELS = {
    "TenantBusinessProfile": ["logo"],
    "ProductImage": ["image"],
    "Invoice": ["file"],
}

def get_tenant_from_instance(instance):
    """Resolve tenant from instance for quota tracking."""
    if hasattr(instance, "tenant"):
        return instance.tenant
    if hasattr(instance, "product") and hasattr(instance.product, "tenant"):
        return instance.product.tenant
    return None

@receiver(pre_save)
def storage_quota_check(sender, instance, **kwargs):
    """
    1. Check if the upload fits within the tenant's storage quota.
    2. Capture old file sizes to calculate delta in post_save.
    """
    model_name = sender.__name__
    if model_name not in TRACKED_STORAGE_MODELS:
        return

    tenant = get_tenant_from_instance(instance)
    if not tenant:
        return

    instance._old_storage_sizes = {}
    
    # Try to get existing instance from DB
    old_instance = sender.objects.filter(pk=instance.pk).first()

    is_restoring = old_instance and getattr(old_instance, "is_deleted", False) and not getattr(instance, "is_deleted", False)

    for field_name in TRACKED_STORAGE_MODELS[model_name]:
        file_field = getattr(instance, field_name)
        
        # Store old size
        old_size = 0
        if old_instance:
            old_field = getattr(old_instance, field_name)
            # If it was already soft-deleted, we treated its size as 0 for the tenant
            if old_field and hasattr(old_field, "size") and not getattr(old_instance, "is_deleted", False):
                try:
                    old_size = old_field.size
                except (OSError, ValueError):
                    pass
        
        instance._old_storage_sizes[field_name] = old_size

        # Quota Check Logic:
        # Case 1: Uploading/Replacing a file on an active record
        # Case 2: Restoring a soft-deleted record (requires checking all tracked files)
        if not getattr(instance, "is_deleted", False):
            delta = 0
            if file_field and hasattr(file_field, "file") and not file_field._committed:
                # new upload or override
                new_size = file_field.size
                delta = new_size - old_size
            elif is_restoring:
                # restore existing files
                if file_field and hasattr(file_field, "size"):
                    delta = file_field.size
            
            if delta > 0:
                QuotaService.check_storage_quota(tenant, delta)

@receiver(post_save)
def storage_usage_update(sender, instance, created, **kwargs):
    """
    Update tenant storage usage after a successful save.
    """
    model_name = sender.__name__
    if model_name not in TRACKED_STORAGE_MODELS:
        return

    tenant = get_tenant_from_instance(instance)
    if not tenant:
        return

    total_delta = 0
    old_sizes = getattr(instance, "_old_storage_sizes", {})
    is_deleted = getattr(instance, "is_deleted", False)

    for field_name in TRACKED_STORAGE_MODELS[model_name]:
        file_field = getattr(instance, field_name)
        
        new_size = 0
        # If record is soft-deleted, we count its usage as 0
        if not is_deleted and file_field and hasattr(file_field, "size"):
            try:
                new_size = file_field.size
            except (OSError, ValueError):
                pass
        
        old_size = old_sizes.get(field_name, 0)
        total_delta += (new_size - old_size)

    if total_delta != 0:
        # Use F() expression for atomic update to avoid race conditions
        from django.db.models import F
        from apps.tenants.models.tenant import Tenant
        
        Tenant.objects.filter(pk=tenant.pk).update(
            storage_used_bytes=F("storage_used_bytes") + total_delta
        )
        # Refresh the local tenant instance if needed (optional)
        tenant.refresh_from_db(fields=["storage_used_bytes"])

@receiver(post_delete)
def storage_usage_decrement(sender, instance, **kwargs):
    """
    Update tenant storage usage after a deletion.
    """
    model_name = sender.__name__
    if model_name not in TRACKED_STORAGE_MODELS:
        return

    tenant = get_tenant_from_instance(instance)
    if not tenant:
        return

    total_removed = 0
    for field_name in TRACKED_STORAGE_MODELS[model_name]:
        file_field = getattr(instance, field_name)
        if file_field and hasattr(file_field, "size"):
            try:
                total_removed += file_field.size
            except (OSError, ValueError):
                pass

    if total_removed > 0:
        from django.db.models import F
        from apps.tenants.models.tenant import Tenant
        
        # Ensure we don't go below zero
        # Note: postgres supports GREATEST(0, field - value)
        # For simplicity and cross-db (if needed), we just subtract.
        Tenant.objects.filter(pk=tenant.pk).update(
            storage_used_bytes=F("storage_used_bytes") - total_removed
        )
