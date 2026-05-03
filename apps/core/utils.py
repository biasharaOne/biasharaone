import pathlib

from django.forms.models import model_to_dict
from django.utils.text import slugify


def get_snapshot(instance):
    """Returns a dictionary representation of the model instance."""
    return model_to_dict(instance)


# Fields that should never be stored in plain text in audit logs
SENSITIVE_FIELDS = ["password", "token", "secret", "key", "cvv", "salt", "signature"]


def get_changeset(old_snapshot, new_snapshot):
    """
    Compares two model snapshots and returns a dictionary of changes.
    Format: {field_name: [old_value, new_value]}
    Automatically redacts sensitive fields.
    """
    changes = {}
    # Combine all keys to ensure we check every field
    all_fields = set(old_snapshot.keys()) | set(new_snapshot.keys())

    for field in all_fields:
        old_val = old_snapshot.get(field)
        new_val = new_snapshot.get(field)

        if old_val != new_val:
            # Mask sensitive data
            if field.lower() in SENSITIVE_FIELDS or any(s in field.lower() for s in ["password", "secret", "token"]):
                old_val = "[REDACTED]" if old_val is not None else None
                new_val = "[REDACTED]" if new_val is not None else None

            # Store as strings for JSON serialization consistency
            changes[field] = [
                str(old_val) if old_val is not None else None,
                str(new_val) if new_val is not None else None,
            ]

    return changes


def tenant_directory_path(instance, filename):
    """
    Generates a siloed path for file uploads:
    tenant_{id}/{model_name_plural}/{filename}
    """
    tenant_id = None

    # 1. Try to find tenant_id from instance
    if hasattr(instance, "tenant_id") and instance.tenant_id:
        tenant_id = instance.tenant_id
    elif hasattr(instance, "tenant") and instance.tenant:
        tenant_id = instance.tenant.id
    elif hasattr(instance, "product") and hasattr(instance.product, "tenant_id"):
        # For ProductImage which is linked to Product
        tenant_id = instance.product.tenant_id
    elif hasattr(instance, "product") and hasattr(instance.product, "tenant") and instance.product.tenant:
        tenant_id = instance.product.tenant.id

    # Failsafe for migrations or background tasks where tenant might be missing
    if not tenant_id:
        tenant_id = "shared"

    model_name = instance._meta.model_name  # noqa: SLF001
    folder_name = f"{model_name}s"

    # Sanitize filename to prevent directory traversal and ensure cloud compatibility
    pure_path = pathlib.Path(filename)
    name = pure_path.stem
    ext = pure_path.suffix
    sanitized_name = slugify(name)
    sanitized_filename = f"{sanitized_name}{ext.lower()}"

    return f"tenant_{tenant_id}/{folder_name}/{sanitized_filename}"
