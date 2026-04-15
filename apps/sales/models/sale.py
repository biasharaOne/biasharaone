from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.managers.tenant import TenantManager
from apps.core.models.base import SoftDeleteModel
from apps.payments.models import Currency


class Sale(SoftDeleteModel):
    """
    Header record for a sell transaction.
    Orchestrates money (Payment vs Debt) and acts as the parent for SaleItems.
    """

    class SaleStatus(models.TextChoices):
        COMPLETED = "COMPLETED", _("Completed")
        CANCELLED = "CANCELLED", _("Cancelled")
        DRAFT = "DRAFT", _("Draft")

    class PaymentMethod(models.TextChoices):
        CASH = "CASH", _("Cash")
        M_PESA = "M_PESA", _("M-Pesa")
        AIRTEL_MONEY = "AIRTEL", _("Airtel Money")
        ORANGE_MONEY = "ORANGE", _("Orange Money")
        AFRIMONEY = "AFRIMONEY", _("AfriMoney")
        BANK_TRANSFER = "BANK", _("Bank Transfer")
        DEBT = "DEBT", _("Full Debt")
        MIXED = "MIXED", _("Mixed (Multiple Methods)")

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="sales",
        verbose_name=_("Tenant"),
    )
    customer = models.ForeignKey(
        "customers.Customer",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="purchases",
        verbose_name=_("Customer"),
    )
    user = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        null=True,
        verbose_name=_("Cashier"),
    )

    # Financials
    total_amount = models.DecimalField(_("Total Amount"), max_digits=12, decimal_places=2)
    paid_amount = models.DecimalField(_("Paid Amount"), max_digits=12, decimal_places=2, default=0)
    debt_amount = models.DecimalField(_("Debt Amount"), max_digits=12, decimal_places=2, default=0)

    currency = models.CharField(
        _("Sale Currency"),
        max_length=3,
        choices=Currency.choices,
        default=Currency.USD,
    )
    effective_exchange_rate = models.DecimalField(
        _("Exchange Rate at Sale"),
        max_digits=12,
        decimal_places=4,
        default=1.0,
        help_text=_("The rate used to convert this sale to the tenant's base currency"),
    )

    payment_method = models.CharField(
        _("Payment Method"),
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.CASH,
    )
    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=SaleStatus.choices,
        default=SaleStatus.COMPLETED,
    )

    # Audit & Context
    reference = models.CharField(_("External Reference"), max_length=100, blank=True)
    metadata = models.JSONField(_("Metadata"), default=dict, blank=True)

    objects = TenantManager()
    all_objects = models.Manager()

    class Meta:
        verbose_name = _("Sale")
        verbose_name_plural = _("Sales")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "status"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"Sale {self.id} - {self.total_amount}"
