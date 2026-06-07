from django.db import models
from django.db.models import functions


class SoftDeleteQuerySet(models.QuerySet):
    """
    QuerySet that handles filter logic for soft-deleted records.
    """

    def delete(self):
        """Soft delete multiple records."""
        deleted_count = self.update(is_deleted=True, deleted_at=functions.Now())
        return deleted_count, {self.model._meta.label: deleted_count}

    def hard_delete(self):
        """Hard delete multiple records."""
        return super().delete()

    def alive(self):
        """Returns only records that are not soft-deleted."""
        return self.filter(is_deleted=False)

    def dead(self):
        """Returns only soft-deleted records."""
        return self.filter(is_deleted=True)


class SoftDeleteManager(models.Manager):
    """
    Manager that automatically filters out soft-deleted records.
    """

    def get_queryset(self):
        return SoftDeleteQuerySet(self.model, using=self._db).alive()

    def with_deleted(self):
        """Returns all records, including soft-deleted ones."""
        return SoftDeleteQuerySet(self.model, using=self._db)

    def only_deleted(self):
        """Returns only soft-deleted records."""
        return SoftDeleteQuerySet(self.model, using=self._db).dead()
