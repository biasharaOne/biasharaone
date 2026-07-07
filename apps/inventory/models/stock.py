from django.db import models
from django.db.models import CheckConstraint
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from apps.core.managers.tenant import TenantManager
from apps.core.models.base import SoftDeleteModel


class Stock(SoftDeleteModel):
    """
    Real-time inventory snapshot of a Variant in a specific Warehouse.
    """

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="inventory_stocks",
        verbose_name=_("Tenant"),
    )
    warehouse = models.ForeignKey(
        "inventory.Warehouse",
        on_delete=models.CASCADE,
        related_name="stocks",
        verbose_name=_("Warehouse"),
    )
    variant = models.ForeignKey(
        "products.ProductVariant",
        on_delete=models.CASCADE,
        related_name="stocks",
        verbose_name=_("Product Variant"),
    )
    quantity = models.DecimalField(
        _("Quantity"),
        max_digits=12,
        decimal_places=3,
        default=0,
    )
    allocated_quantity = models.DecimalField(
        _("Allocated Quantity"),
        max_digits=12,
        decimal_places=3,
        default=0,
    )

    last_counted_at = models.DateTimeField(
        _("Last Counted At"),
        null=True,
        blank=True,
        help_text=_("Timestamp of the last physical inventory count"),
    )

    objects = TenantManager()  # type: ignore[misc]
    all_objects = models.Manager()  # type: ignore[misc]

    class Meta:
        verbose_name = _("Stock")
        verbose_name_plural = _("Stocks")
        unique_together = ("warehouse", "variant")
        constraints = [
            CheckConstraint(
                condition=Q(quantity__gte=0),
                name="inventory_stock_quantity_not_negative",
            ),
        ]
        indexes = [
            models.Index(fields=["warehouse", "variant"]),
        ]

    def __str__(self):
        return f"{self.variant.sku} @ {self.warehouse.code}: {self.quantity}"
