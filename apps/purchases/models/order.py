from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models.base import BaseModel


class PurchaseOrder(BaseModel):
    """
    A record of inventory purchased from a supplier.
    """

    class Status(models.TextChoices):
        DRAFT = "DRAFT", _("Draft")
        PENDING = "PENDING", _("Pending Delivery")
        COMPLETED = "COMPLETED", _("Completed")
        CANCELLED = "CANCELLED", _("Cancelled")

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="purchase_orders",
    )
    supplier = models.ForeignKey(
        "purchases.Supplier",
        on_delete=models.CASCADE,
        related_name="orders",
    )
    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    order_date = models.DateField(_("Order Date"))
    expected_date = models.DateField(_("Expected Delivery Date"), null=True, blank=True)

    total_amount = models.DecimalField(_("Total Amount"), max_digits=12, decimal_places=2, default=0.00)
    amount_paid = models.DecimalField(_("Amount Paid"), max_digits=12, decimal_places=2, default=0.00)

    created_by = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_purchases",
    )
    notes = models.TextField(_("Notes"), blank=True)

    class Meta:
        verbose_name = _("Purchase Order")
        verbose_name_plural = _("Purchase Orders")
        ordering = ["-order_date", "-created_at"]

    def __str__(self):
        return f"PO #{self.id} - {self.supplier.name}"


class PurchaseItem(BaseModel):
    """
    Individual items purchased within a PurchaseOrder.
    """

    order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name="items",
    )
    product_variant = models.ForeignKey(
        "products.ProductVariant",
        on_delete=models.PROTECT,
        related_name="purchase_items",
    )
    quantity = models.DecimalField(_("Quantity"), max_digits=10, decimal_places=2)
    unit_cost = models.DecimalField(_("Unit Cost"), max_digits=10, decimal_places=2)
    total_cost = models.DecimalField(_("Total Cost"), max_digits=12, decimal_places=2)

    class Meta:
        verbose_name = _("Purchase Item")
        verbose_name_plural = _("Purchase Items")
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.quantity} x {self.product_variant.sku} for PO #{self.order.id}"
