import uuid

from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.core.managers.soft_delete import SoftDeleteManager
from apps.core.uuid7 import is_valid_uuid7, uuid7


class BaseModel(models.Model):
    """
    Base abstract model providing UUID primary keys and timestamps.
    Used by all models in the Biashara platform.
    Supports time-sortable UUIDv7 for conflict-free edge synchronization.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_("ID"),
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Created at"),
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Updated at"),
    )

    @classmethod
    def generate_uuid7(cls) -> uuid.UUID:
        """Generates an RFC 9562 time-sortable UUIDv7 for offline-first replication."""
        return uuid7()

    def has_uuid7_id(self) -> bool:
        """Returns True if this instance's primary key is an RFC 9562 UUIDv7."""
        return is_valid_uuid7(self.id)

    class Meta:
        abstract = True
        ordering = ["-created_at"]


class SoftDeleteModel(BaseModel):
    """
    Abstract model adding soft-delete capabilities.
    Does not remove records from DB; marks them as deleted instead.
    """

    deleted_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Deleted at"),
    )
    is_deleted = models.BooleanField(
        default=False,
        verbose_name=_("Is deleted"),
    )

    # All models extending SoftDeleteModel get the SoftDeleteManager,
    # which filters out deleted records by default and provides
    # with_deleted(), only_deleted() methods.
    objects = SoftDeleteManager()
    all_objects = models.Manager()

    class Meta:
        abstract = True

    def delete(self, using=None, keep_parents=False):  # noqa: FBT002
        """Soft delete the record."""
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_deleted", "deleted_at"])

    def restore(self):
        """Restore a soft-deleted record."""
        self.is_deleted = False
        self.deleted_at = None
        self.save(update_fields=["is_deleted", "deleted_at"])

    def hard_delete(self, using=None, keep_parents=False):  # noqa: FBT002
        """Actually delete the record from the database."""
        super().delete(using=using, keep_parents=keep_parents)
