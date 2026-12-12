from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.managers.tenant import TenantManager
from apps.core.models.base import SoftDeleteModel


class InventoryAdjustment(SoftDeleteModel):
    """
    Formal request/record of a stock correction (Damage, Loss, etc.).
    """

    class AdjustmentReason(models.TextChoices):
        DAMAGE = "DAMAGE", _("Damaged Goods")
        LOSS = "LOSS", _("Lost / Stolen")
        CORRECTION = "CORRECTION", _("Data Entry Correction")
        EXPIRED = "EXPIRED", _("Expired Stock")
        OTHER = "OTHER", _("Other Discrepancy")

    class Status(models.TextChoices):
        PENDING = "PENDING", _("Pending Approval")
        APPROVED = "APPROVED", _("Approved & Committed")
        REJECTED = "REJECTED", _("Rejected")

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="inventory_adjustments",
        verbose_name=_("Tenant"),
    )
    warehouse = models.ForeignKey(
        "inventory.Warehouse",
        on_delete=models.CASCADE,
        related_name="adjustments",
        verbose_name=_("Warehouse"),
    )
    user = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        null=True,
        verbose_name=_("Requested By"),
    )

    reason = models.CharField(
        _("Reason"),
        max_length=20,
        choices=AdjustmentReason.choices,
    )
    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    notes = models.TextField(_("Notes"), blank=True)

    # These fields store the aggregate request,
    # specific line items could be added if you want multi-item adjustments.
    # For now, we keep it simple: one adjustment per record for better audit.
    variant = models.ForeignKey(
        "products.ProductVariant",
        on_delete=models.CASCADE,
        related_name="adjustments",
    )
    quantity_change = models.DecimalField(
        _("Quantity Change"),
        max_digits=12,
        decimal_places=3,
        help_text=_("Negative for loss, positive for correction find"),
    )

    objects = TenantManager()  # type: ignore[misc]
    all_objects = models.Manager()  # type: ignore[misc]

    class Meta:
        verbose_name = _("Inventory Adjustment")
        verbose_name_plural = _("Inventory Adjustments")
        ordering = ["-created_at"]

    def __str__(self):
        return f"Adjustment {self.reason} for {self.variant.sku} ({self.status})"
