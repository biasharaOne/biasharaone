from django.db import models
from django.utils.translation import gettext_lazy as _
from django_fsm import FSMField
from django_fsm import transition

from apps.core.managers.tenant import TenantManager
from apps.core.models.base import SoftDeleteModel


class Sale(SoftDeleteModel):
    """
    Header record for a sell transaction.
    Orchestrates money (Payment vs Debt) and acts as the parent for SaleItems.
    """

    class SaleStatus(models.TextChoices):
        DRAFT = "DRAFT", _("Draft")
        PENDING_PAYMENT = "PENDING_PAYMENT", _("Pending Payment")
        PARTIALLY_PAID = "PARTIALLY_PAID", _("Partially Paid")
        PAID = "PAID", _("Paid")
        FULFILLED = "FULFILLED", _("Fulfilled")
        CANCELLED = "CANCELLED", _("Cancelled")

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
        default="USD",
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
    status = FSMField(
        _("Status"),
        choices=SaleStatus.choices,
        default=SaleStatus.DRAFT,
    )

    # Transitions
    @transition(field=status, source=SaleStatus.DRAFT, target=SaleStatus.PENDING_PAYMENT)
    def submit_for_payment(self):
        pass

    @transition(field=status, source=SaleStatus.PENDING_PAYMENT, target=SaleStatus.PARTIALLY_PAID)
    def mark_partially_paid(self):
        pass

    @transition(field=status, source=[SaleStatus.PENDING_PAYMENT, SaleStatus.PARTIALLY_PAID], target=SaleStatus.PAID)
    def mark_paid(self):
        pass

    @transition(field=status, source=SaleStatus.PAID, target=SaleStatus.FULFILLED)
    def fulfill(self):
        pass

    @transition(field=status, source=[SaleStatus.DRAFT, SaleStatus.PENDING_PAYMENT], target=SaleStatus.CANCELLED)
    def cancel(self):
        pass

    # Audit & Context
    reference = models.CharField(_("External Reference"), max_length=100, blank=True)
    metadata = models.JSONField(_("Metadata"), default=dict, blank=True)

    objects = TenantManager()  # type: ignore[misc]
    all_objects = models.Manager()  # type: ignore[misc]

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
