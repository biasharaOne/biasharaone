from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models.base import SoftDeleteModel


class Currency(models.TextChoices):
    USD = "USD", _("US Dollar")
    CDF = "CDF", _("Congolese Franc")
    EUR = "EUR", _("Euro")
    XAF = "XAF", _("Central African CFA franc")
    XOF = "XOF", _("West African CFA franc")
    KES = "KES", _("Kenyan Shilling")
    ZAR = "ZAR", _("South African Rand")
    RWF = "RWF", _("Rwandan Franc")
    TZS = "TZS", _("Tanzanian Shilling")
    UGX = "UGX", _("Ugandan Shilling")


class ExchangeRateLog(SoftDeleteModel):
    """
    History of exchange rates for a specific tenant.
    Allows for tracking how rates changed over time.
    """

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="exchange_rate_logs",
        verbose_name=_("Tenant"),
    )
    from_currency = models.CharField(
        _("From Currency"),
        max_length=3,
        default="USD",
    )
    to_currency = models.CharField(
        _("To Currency"),
        max_length=3,
        default="CDF",
    )
    rate = models.DecimalField(
        _("Exchange Rate"),
        max_digits=12,
        decimal_places=4,
        help_text=_("How many units of 'To' for 1 unit of 'From'"),
    )
    user = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        null=True,
        verbose_name=_("Updated By"),
    )

    class Meta:
        verbose_name = _("Exchange Rate Log")
        verbose_name_plural = _("Exchange Rate Logs")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "created_at"]),
        ]

    def __str__(self):
        return f"{self.tenant.name}: 1 {self.from_currency} = {self.rate} {self.to_currency} (@ {self.created_at})"
