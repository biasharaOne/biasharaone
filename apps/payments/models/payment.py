from django.db import models
from django.utils.translation import gettext_lazy as _
from apps.core.models.base import SoftDeleteModel
from apps.core.managers.tenant import TenantManager
from .currency import Currency

class Payment(SoftDeleteModel):
    """
    Centralized record for every money inflow in the system.
    Supports multi-currency and links to Sales or Customer Debt.
    """
    class PaymentStatus(models.TextChoices):
        PENDING = "PENDING", _("Pending")
        SUCCESS = "SUCCESS", _("Success")
        FAILED = "FAILED", _("Failed")
        REFUNDED = "REFUNDED", _("Refunded")

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="payments",
        verbose_name=_("Tenant")
    )
    
    # Financials
    amount = models.DecimalField(_("Amount"), max_digits=12, decimal_places=2)
    currency = models.CharField(
        _("Currency"),
        max_length=3,
        choices=Currency.choices,
        default=Currency.USD
    )
    
    # What the customer actually gave
    original_amount = models.DecimalField(
        _("Original Amount"), 
        max_digits=12, 
        decimal_places=2,
        null=True,
        blank=True
    )
    original_currency = models.CharField(
        _("Original Currency"),
        max_length=3,
        choices=Currency.choices,
        null=True,
        blank=True
    )
    
    # Original value in normalized currency (for analytics)
    exchange_rate = models.DecimalField(
        _("Exchange Rate Used"),
        max_digits=12,
        decimal_places=4,
        default=1.0
    )
    
    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.SUCCESS
    )
    
    payment_method = models.CharField(
        _("Payment Method"),
        max_length=50,
        help_text=_("e.g. M-PESA, Cash, Bank")
    )

    # Relationships (Optional depending on context)
    sale = models.ForeignKey(
        "sales.Sale",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transaction_payments",
        verbose_name=_("Linked Sale")
    )
    customer = models.ForeignKey(
        "customers.Customer",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payments",
        verbose_name=_("Customer")
    )
    user = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        null=True,
        verbose_name=_("Recorded By")
    )

    # Audit & Traceability
    reference = models.CharField(_("Transaction Reference"), max_length=100, blank=True)
    metadata = models.JSONField(_("Metadata"), default=dict, blank=True)

    objects = TenantManager()
    all_objects = models.Manager()

    class Meta:
        verbose_name = _("Payment")
        verbose_name_plural = _("Payments")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "status"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["payment_method"]),
        ]

    def __str__(self):
        return f"{self.payment_method} - {self.amount} {self.currency} ({self.status})"
