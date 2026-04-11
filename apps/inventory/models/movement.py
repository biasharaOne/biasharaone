from django.db import models
from django.utils.translation import gettext_lazy as _
from apps.core.models.base import BaseModel
from apps.payments.models import Currency

class StockMovement(BaseModel):
    """
    Immutable ledger of all inventory transactions.
    Acts as the audit trail for "Who, When, What".
    """
    class MovementType(models.TextChoices):
        RECEIPT = "RECEIPT", _("Goods Receipt (Incoming)")
        SHIPMENT = "SHIPMENT", _("Shipment (Outgoing)")
        TRANSFER = "TRANSFER", _("Internal Transfer")
        ADJUSTMENT = "ADJUSTMENT", _("Inventory Adjustment")
        RETURN = "RETURN", _("Customer Return")
        SALE = "SALE", _("Sales Deduction")

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="stock_movements",
        verbose_name=_("Tenant")
    )
    variant = models.ForeignKey(
        "products.ProductVariant",
        on_delete=models.CASCADE,
        related_name="movements",
        verbose_name=_("Product Variant")
    )
    
    # Source and Destination (Both null means pure adjustment or external)
    from_warehouse = models.ForeignKey(
        "inventory.Warehouse",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="outgoing_movements",
        verbose_name=_("From Warehouse")
    )
    to_warehouse = models.ForeignKey(
        "inventory.Warehouse",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="incoming_movements",
        verbose_name=_("To Warehouse")
    )
    
    quantity = models.DecimalField(_("Quantity Moved"), max_digits=12, decimal_places=3)
    unit_cost = models.DecimalField(
        _("Unit Cost / Supply Price"), 
        max_digits=12, 
        decimal_places=2,
        null=True,
        blank=True,
        help_text=_("The cost per unit at the time of movement (e.g. Purchase price)")
    )
    currency = models.CharField(
        _("Currency"),
        max_length=3,
        choices=Currency.choices,
        default=Currency.USD
    )
    type = models.CharField(
        _("Movement Type"), 
        max_length=20, 
        choices=MovementType.choices
    )
    
    # Audit Traceability
    user = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        null=True,
        verbose_name=_("Performed By")
    )
    reference = models.CharField(
        _("Reference Number"), 
        max_length=100, 
        blank=True,
        help_text=_("e.g. Order ID, Adjustment ID, or Invoice Number")
    )
    metadata = models.JSONField(
        _("Metadata"), 
        default=dict, 
        blank=True,
        help_text=_("Future-ready context for AI/Analytics (e.g. Reason, Device ID)")
    )

    class Meta:
        verbose_name = _("Stock Movement")
        verbose_name_plural = _("Stock Movements")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "variant"]),
            models.Index(fields=["type"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"{self.type}: {self.quantity} x {self.variant.sku}"
