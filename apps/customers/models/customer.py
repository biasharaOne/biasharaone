from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.managers.tenant import TenantManager
from apps.core.models.base import SoftDeleteModel


class Customer(SoftDeleteModel):
    """
    Profile of a frequent or loyal customer.
    Tied to a specific tenant for strict data isolation.
    """

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="customers",
        verbose_name=_("Tenant"),
    )
    name = models.CharField(_("Full Name"), max_length=255)
    phone = models.CharField(
        _("Phone Number"),
        max_length=20,
        help_text=_("Mandatory. Unique per tenant."),
    )
    email = models.EmailField(_("Email Address"), blank=True)
    address = models.TextField(_("Physical Address"), blank=True)

    # Financial State
    credit_limit = models.DecimalField(
        _("Credit Limit"),
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text=_("Maximum allowed debt for this customer"),
    )
    total_debt = models.DecimalField(
        _("Total Debt"),
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text=_("Current amount owed. Managed via Debt Ledger."),
    )

    is_active = models.BooleanField(_("Is Active"), default=True)

    objects = TenantManager()  # type: ignore[misc]
    all_objects = models.Manager()  # type: ignore[misc]

    class Meta:
        verbose_name = _("Customer")
        verbose_name_plural = _("Customers")
        unique_together = ("tenant", "phone")
        indexes = [
            models.Index(fields=["tenant", "phone"]),
            models.Index(fields=["name"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.phone})"
