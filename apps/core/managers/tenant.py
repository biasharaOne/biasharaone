from django.db import models
from .soft_delete import SoftDeleteManager, SoftDeleteQuerySet

class TenantQuerySet(SoftDeleteQuerySet):
    """
    QuerySet that handles tenant-scoped filtering and soft-delete logic.
    """
    def filter_by_tenant(self, tenant_id):
        """Filter the queryset by a specific tenant ID."""
        return self.filter(tenant_id=tenant_id)


class TenantManager(SoftDeleteManager):
    """
    Manager that integrates soft-delete and tenant-context filtering.
    Note: Filtering by the active tenant context should be done in ViewSets or Middleware.
    This manager provides the utility methods.
    """
    def get_queryset(self):
        return TenantQuerySet(self.model, using=self._db).alive()

    def filter_by_tenant(self, tenant_id):
        return self.get_queryset().filter_by_tenant(tenant_id)
