from django.db import models
from django.utils.translation import gettext_lazy as _
from apps.core.models.base import SoftDeleteModel
from apps.payments.models import Currency

class Tenant(SoftDeleteModel):
    """
    Tenant model representing a company/client in the Boutika platform.
    Controls access and data isolation for all other entities.
    """
    name = models.CharField(
        max_length=255,
        verbose_name=_("Company Name")
    )
    subdomain = models.SlugField(
        max_length=100,
        unique=True,
        verbose_name=_("Subdomain")
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name=_("Is Active")
    )
    settings = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_("Tenant Settings")
    )
    current_exchange_rate = models.DecimalField(
        _("Taux de change (USD -> CDF)"),
        max_digits=10,
        decimal_places=2,
        default=2500.00,
        help_text=_("1 USD = ??? CDF")
    )
    base_currency = models.CharField(
        _("Management Currency"),
        max_length=3,
        choices=Currency.choices,
        default=Currency.USD,
        help_text=_("The primary currency for accounting and analytics")
    )

    class Meta:
        verbose_name = _("Tenant")
        verbose_name_plural = _("Tenants")
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.subdomain})"

    @property
    def active_plan(self):
        """Helper to get the tenant's current subscription plan."""
        if hasattr(self, "subscription"):
            return self.subscription.plan
        return None
