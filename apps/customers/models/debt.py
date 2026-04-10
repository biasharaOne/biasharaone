from django.db import models
from django.utils.translation import gettext_lazy as _
from apps.core.models.base import BaseModel

class DebtRecord(BaseModel):
    """
    Immutable ledger for customer debt transactions.
    Tracks credit extension and payments.
    """
    class RecordType(models.TextChoices):
        CREDIT_SALE = "CREDIT_SALE", _("Credit Sale (Borrow)")
        PAYMENT = "PAYMENT", _("Debt Payment (Repay)")
        ADJUSTMENT = "ADJUSTMENT", _("Manual Adjustment")
        REFUND = "REFUND", _("Refund to Balance")

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="debt_records",
        verbose_name=_("Tenant")
    )
    customer = models.ForeignKey(
        "customers.Customer",
        on_delete=models.CASCADE,
        related_name="debt_history",
        verbose_name=_("Customer")
    )
    
    amount = models.DecimalField(
        _("Amount"), 
        max_digits=12, 
        decimal_places=2,
        help_text=_("Positive for borrowing, negative for payments.")
    )
    type = models.CharField(
        _("Record Type"), 
        max_length=20, 
        choices=RecordType.choices
    )
    
    # Traceability
    user = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        null=True,
        verbose_name=_("Performed By")
    )
    reference = models.CharField(
        _("Reference"), 
        max_length=100, 
        blank=True,
        help_text=_("e.g. Sale ID or Receipt Number")
    )
    metadata = models.JSONField(
        _("Metadata"), 
        default=dict, 
        blank=True,
        help_text=_("Context for the transaction (Payment method, Reason codes)")
    )

    class Meta:
        verbose_name = _("Debt Record")
        verbose_name_plural = _("Debt Records")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "customer"]),
            models.Index(fields=["type"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"{self.customer.name} - {self.type}: {self.amount}"
