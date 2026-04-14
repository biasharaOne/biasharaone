from django.db import models
from django.utils.translation import gettext_lazy as _
from apps.core.models.base import BaseModel

class SubscriptionPlan(BaseModel):
    """
    Registry of available subscription tiers for Boutika Tenants.
    Controls quotas and access to advanced features.
    """
    name = models.CharField(_("Plan Name"), max_length=100, unique=True)
    slug = models.SlugField(_("Slug"), max_length=100, unique=True)
    description = models.TextField(_("Description"), blank=True)
    
    price_monthly = models.DecimalField(_("Monthly Price"), max_digits=12, decimal_places=2, default=0.00)
    
    # Quotas
    max_products = models.IntegerField(_("Max Products"), default=50, help_text=_("0 for unlimited"))
    max_staff = models.IntegerField(_("Max Staff"), default=5, help_text=_("0 for unlimited"))
    allow_images = models.BooleanField(_("Allow Product Images"), default=False)
    max_storage_mb = models.PositiveIntegerField(
        _("Max Storage (MB)"), 
        default=100, 
        help_text=_("0 for unlimited")
    )
    
    # Granular Capability Mask
    restricted_capabilities = models.JSONField(
        _("Restricted Capabilities"), 
        default=list, 
        blank=True,
        help_text=_("List of capability names (e.g. 'reports.financials.view') that this plan explicitly FORBIDS.")
    )

    class Meta:
        verbose_name = _("Subscription Plan")
        verbose_name_plural = _("Subscription Plans")

    def __str__(self):
        return f"{self.name} (${self.price_monthly}/mo)"


class Subscription(BaseModel):
    """
    Active relationship between a Tenant and a SubscriptionPlan.
    """
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", _("Active")
        TRIALING = "TRIALING", _("Trialing")
        PAST_USE = "PAST_DUE", _("Past Due")
        SUSPENDED = "SUSPENDED", _("Suspended")
        CANCELED = "CANCELED", _("Canceled")
        DELETED = "DELETED", _("Deleted")

    tenant = models.OneToOneField(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="subscription",
        verbose_name=_("Tenant")
    )
    plan = models.ForeignKey(
        SubscriptionPlan,
        on_delete=models.PROTECT,
        related_name="subscriptions",
        verbose_name=_("Plan")
    )
    
    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE
    )
    
    start_date = models.DateTimeField(_("Start Date"), auto_now_add=True)
    current_period_end = models.DateTimeField(_("Current Period End"), null=True, blank=True)
    cancel_at_period_end = models.BooleanField(_("Cancel at Period End"), default=False)

    class Meta:
        verbose_name = _("Subscription")
        verbose_name_plural = _("Subscriptions")

    def __str__(self):
        return f"{self.tenant.name} - {self.plan.name} ({self.status})"
