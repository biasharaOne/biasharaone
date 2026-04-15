from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models.base import BaseModel


class SaleItem(BaseModel):
    """
    Line item for a sale.
    Stores unit price at time of sale to ensure historical data integrity.
    """

    sale = models.ForeignKey(
        "sales.Sale",
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name=_("Sale"),
    )
    variant = models.ForeignKey(
        "products.ProductVariant",
        on_delete=models.PROTECT,
        related_name="sale_items",
        verbose_name=_("Product Variant"),
    )
    warehouse = models.ForeignKey(
        "inventory.Warehouse",
        on_delete=models.PROTECT,
        related_name="sale_items",
        verbose_name=_("Warehouse"),
    )

    quantity = models.DecimalField(_("Quantity"), max_digits=12, decimal_places=2)
    unit_price = models.DecimalField(_("Unit Price"), max_digits=12, decimal_places=2)
    subtotal = models.DecimalField(_("Subtotal"), max_digits=12, decimal_places=2)

    class Meta:
        verbose_name = _("Sale Item")
        verbose_name_plural = _("Sale Items")

    def __str__(self):
        return f"{self.variant.sku} x {self.quantity}"
