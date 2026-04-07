from django.db import models
from django.utils.translation import gettext_lazy as _
from .base import SoftDeleteModel
from apps.core.managers.tenant import TenantManager

class TenantModel(SoftDeleteModel):
    """
    Abstract model for all tenant-scoped data.
    Ensures that every record is linked to a tenant and supports soft-delete.
    """
    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="%(class)s_related",
        verbose_name=_("Tenant")
    )

    objects = TenantManager()

    class Meta:
        abstract = True
