import logging

from django.contrib.contenttypes.models import ContentType
from django.db.models.signals import post_delete
from django.db.models.signals import post_save
from django.db.models.signals import pre_save
from django.dispatch import receiver

from apps.core.context import getattr_audit_context
from apps.core.models.audit import AuditLog
from apps.core.models.base import BaseModel
from apps.core.utils import get_changeset
from apps.core.utils import get_snapshot

logger = logging.getLogger(__name__)

# Models to skip auditing
EXCLUDED_MODELS = ["AuditLog"]


def is_auditable(sender):
    """Check if the model should be audited."""
    return issubclass(sender, BaseModel) and sender.__name__ not in EXCLUDED_MODELS


@receiver(pre_save)
def audit_pre_save(sender, instance, **kwargs):
    """Captures the state of the instance before it is saved."""
    if not is_auditable(sender):
        return

    if instance.pk:
        try:
            # We use .get() to get the current state from the database.
            # Use with_deleted() if available to find soft-deleted records (important for RESTORE log)
            manager = sender.objects
            if hasattr(manager, "with_deleted"):
                manager = manager.with_deleted()

            old_instance = manager.get(pk=instance.pk)
            instance._old_snapshot = get_snapshot(old_instance)  # noqa: SLF001
        except sender.DoesNotExist:
            instance._old_snapshot = {}  # noqa: SLF001
    else:
        instance._old_snapshot = {}  # noqa: SLF001


@receiver(post_save)
def audit_post_save(sender, instance, created, **kwargs):
    """Logs the creation or update of an instance."""
    if not is_auditable(sender):
        return

    action = AuditLog.Action.CREATE if created else AuditLog.Action.UPDATE

    # Handle SoftDeleteModel restore action
    if not created and hasattr(instance, "is_deleted"):
        old_is_deleted = instance._old_snapshot.get("is_deleted", False)  # noqa: SLF001
        if old_is_deleted and not instance.is_deleted:
            action = AuditLog.Action.RESTORE

    change_set = {}
    if not created:
        new_snapshot = get_snapshot(instance)
        change_set = get_changeset(instance._old_snapshot, new_snapshot)  # noqa: SLF001

        # If it's an update but no tracked fields changed, skip logging
        if not change_set and action == AuditLog.Action.UPDATE:
            return

    log_audit(instance, action, change_set)


@receiver(post_delete)
def audit_post_delete(sender, instance, **kwargs):
    """Logs the deletion of an instance."""
    if not is_auditable(sender):
        return

    # For SoftDeleteModel, the 'delete()' method usually calls save()
    # which is handled by audit_post_save as an UPDATE.
    # post_delete is only for hard deletes.
    log_audit(instance, AuditLog.Action.DELETE)


def log_audit(instance, action, change_set=None, user=None, ip=None, ua=None):
    """Helper to create the AuditLog entry using context metadata."""
    try:
        # Use provided values or fallback to context metadata
        user = user or getattr_audit_context("user")
        ip = ip or getattr_audit_context("ip_address")
        ua = ua or getattr_audit_context("user_agent")

        # Resolve Tenant
        tenant_id = None

        # 1. Try instance.tenant_id
        if hasattr(instance, "tenant_id"):
            tenant_id = instance.tenant_id
        # 2. Try instance.tenant.id
        elif hasattr(instance, "tenant") and instance.tenant:
            tenant_id = instance.tenant.id
        # 3. If instance is Tenant itself
        elif instance.__class__.__name__ == "Tenant":
            tenant_id = instance.pk
        # 4. Try resolving from User
        elif user:
            tenant_id = getattr(user, "tenant_id", None)

        if not tenant_id:
            # Failsafe: Log warning but don't orphan the log if it's a Tenant creation/deletion
            logger.warning("Auditing action %s on %s without tenant context.", action, instance)
            return

        AuditLog.objects.create(
            tenant_id=tenant_id,
            user=user,
            action=action,
            content_type=ContentType.objects.get_for_model(instance),
            object_id=instance.pk,
            change_set=change_set or {},
            ip_address=ip,
            user_agent=ua,
        )
    except Exception:
        # Never let audit logging crash the main transaction
        logger.exception("Audit log failed")
