from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.managers.tenant import TenantManager
from apps.core.models.base import SoftDeleteModel


class Warehouse(SoftDeleteModel):
    """
    Physical storage location within a tenant space.
    """

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="warehouses",
        verbose_name=_("Tenant"),
    )
    name = models.CharField(_("Name"), max_length=255)
    code = models.CharField(
        _("Code"),
        max_length=50,
        help_text=_("Internal identifier, e.g. WH-01"),
        blank=True,
    )
    address = models.TextField(_("Address"), blank=True)
    is_active = models.BooleanField(_("Is Active"), default=True)

    objects = TenantManager()  # type: ignore[misc]
    all_objects = models.Manager()  # type: ignore[misc]

    class Meta:
        verbose_name = _("Warehouse")
        verbose_name_plural = _("Warehouses")
        unique_together = ("tenant", "code")
        indexes = [
            models.Index(fields=["tenant", "code"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.code})"
