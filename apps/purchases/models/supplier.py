from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models.base import BaseModel


class Supplier(BaseModel):
    """
    Suppliers or wholesalers that the merchant buys inventory from.
    """

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="suppliers",
    )
    name = models.CharField(_("Name"), max_length=255)
    phone = models.CharField(_("Phone Number"), max_length=50, blank=True)
    email = models.EmailField(_("Email"), blank=True)
    address = models.TextField(_("Address"), blank=True)
    is_active = models.BooleanField(default=True)
    total_debt = models.DecimalField(
        _("Total Debt Owed to Supplier"),
        max_digits=12,
        decimal_places=2,
        default=0.00,
    )

    class Meta:
        verbose_name = _("Supplier")
        verbose_name_plural = _("Suppliers")
        unique_together = ["tenant", "name"]
        ordering = ["-created_at"]

    def __str__(self):
        return self.name
