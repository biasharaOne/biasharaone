from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models.audit import AuditLog
from apps.core.models.base import BaseModel
from apps.core.models.base import SoftDeleteModel
from apps.core.signals.audit import log_audit


class SubscriptionPlan(SoftDeleteModel):
    """
    Registry of available subscription tiers for Biashara Tenants.
    Controls quotas and access to advanced features.
    """

    name = models.CharField(_("Plan Name"), max_length=100, unique=True)
    slug = models.SlugField(
        _("Slug"),
        max_length=100,
        unique=True,
        help_text=_("Unique identifier used for API and logic."),
    )
    description = models.TextField(_("Description"), blank=True)

    # Pricing
    price_monthly = models.DecimalField(_("Monthly Price"), max_digits=12, decimal_places=2, default=0.00)
    price_yearly = models.DecimalField(_("Yearly Price"), max_digits=12, decimal_places=2, default=0.00)
    currency = models.CharField(_("Currency"), max_length=3, default="USD")

    # Visibility & Policy
    is_active = models.BooleanField(
        _("Is Active"),
        default=True,
        help_text=_("If false, hidden from new registrations."),
    )
    is_public = models.BooleanField(
        _("Is Public"),
        default=True,
        help_text=_("If false, only available via manual admin assignment."),
    )
    trial_days = models.PositiveIntegerField(_("Trial Days"), default=14)

    # Advanced Controls (JSONB)
    quotas = models.JSONField(
        _("Quotas"),
        default=dict,
        blank=True,
        help_text=_("Numeric limits (e.g. max_users, max_products, storage_mb)."),
    )
    features = models.JSONField(
        _("Features"),
        default=dict,
        blank=True,
        help_text=_("Boolean feature flags (e.g. pos_enabled, custom_domain)."),
    )

    def __init__(self, *args, **kwargs):
        # Intercept legacy quota/feature fields from kwargs
        legacy_quotas = ["max_products", "max_staff", "max_storage_mb", "max_invoices"]
        legacy_features = ["allow_images", "restricted_capabilities"]

        quotas_dict = kwargs.get("quotas", {})
        if quotas_dict is None:
            quotas_dict = {}
        features_dict = kwargs.get("features", {})
        if features_dict is None:
            features_dict = {}

        for key in legacy_quotas:
            if key in kwargs:
                quotas_dict[key] = kwargs.pop(key)

        for key in legacy_features:
            if key in kwargs:
                features_dict[key] = kwargs.pop(key)

        if quotas_dict:
            kwargs["quotas"] = quotas_dict
        if features_dict:
            kwargs["features"] = features_dict

        super().__init__(*args, **kwargs)

    @property
    def max_products(self) -> int:
        quotas = self.quotas or {}
        return quotas.get("max_products", 0)

    @max_products.setter
    def max_products(self, value: int) -> None:
        if not self.quotas:
            self.quotas = {}
        self.quotas["max_products"] = value

    @property
    def max_staff(self) -> int:
        quotas = self.quotas or {}
        return quotas.get("max_staff", 0)

    @max_staff.setter
    def max_staff(self, value: int) -> None:
        if not self.quotas:
            self.quotas = {}
        self.quotas["max_staff"] = value

    @property
    def max_storage_mb(self) -> int:
        quotas = self.quotas or {}
        return quotas.get("max_storage_mb", 0)

    @max_storage_mb.setter
    def max_storage_mb(self, value: int) -> None:
        if not self.quotas:
            self.quotas = {}
        self.quotas["max_storage_mb"] = value

    @property
    def max_invoices(self) -> int:
        quotas = self.quotas or {}
        return quotas.get("max_invoices", 0)

    @max_invoices.setter
    def max_invoices(self, value: int) -> None:
        if not self.quotas:
            self.quotas = {}
        self.quotas["max_invoices"] = value

    @property
    def allow_images(self) -> bool:
        features = self.features or {}
        return features.get("allow_images", True)

    @allow_images.setter
    def allow_images(self, value: bool) -> None:
        if not self.features:
            self.features = {}
        self.features["allow_images"] = value

    @property
    def restricted_capabilities(self) -> list[str]:
        features = self.features or {}
        return features.get("restricted_capabilities", [])

    @restricted_capabilities.setter
    def restricted_capabilities(self, value: list[str]) -> None:
        if not self.features:
            self.features = {}
        self.features["restricted_capabilities"] = value

    class Meta:
        verbose_name = _("Subscription Plan")
        verbose_name_plural = _("Subscription Plans")
        ordering = ["price_monthly"]

    def __str__(self):
        return f"{self.name} ({self.price_monthly} {self.currency}/mo)"

    def delete(self, *args, **kwargs):
        """
        Custom soft-delete logic:
        1. Deactivates the plan.
        2. Migrates all active subscriptions to the 'Free' plan.
        3. Prevents deletion of the 'Free' plan itself.
        """
        from django.db import transaction

        if self.slug == "free":
            # Safety: Never allow deleting the baseline plan, just deactivate it if needed
            self.is_active = False
            self.save()
            return

        with transaction.atomic():
            # 1. Find or create the fallback 'Free' plan
            free_plan, _ = SubscriptionPlan.all_objects.get_or_create(
                slug="free",
                defaults={
                    "name": "Free Plan",
                    "price_monthly": 0,
                    "is_active": True,
                    "is_public": True,
                    "quotas": {"max_users": 1, "max_products": 10},
                },
            )

            # 2. Identify all affected subscriptions
            affected_subs = self.subscriptions.all()
            sub_count = affected_subs.count()

            if sub_count > 0:
                # 3. Batch migrate subscriptions to Free
                affected_subs.update(plan=free_plan)

                # 4. Log a system audit event for transparency
                log_audit(
                    self,
                    AuditLog.Action.SYSTEM,
                    change_set={
                        "action": "cascade_migration_on_delete",
                        "affected_tenants_count": sub_count,
                        "target_plan": "free",
                    },
                )

            # 5. Deactivate and proceed with soft-delete
            self.is_active = False
            # We must save is_active manually because SoftDeleteModel.delete()
            # uses update_fields=['is_deleted', 'deleted_at'] which ignores other changes.
            self.save(update_fields=["is_active"])
            super().delete(*args, **kwargs)

    def save(self, *args, **kwargs):
        is_new = self._state.adding
        super().save(*args, **kwargs)

        # Log creation/update for forensic auditing
        action = AuditLog.Action.CREATE if is_new else AuditLog.Action.UPDATE
        log_audit(self, action, change_set={"name": self.name, "slug": self.slug, "price": str(self.price_monthly)})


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
        verbose_name=_("Tenant"),
    )
    plan = models.ForeignKey(
        SubscriptionPlan,
        on_delete=models.PROTECT,
        related_name="subscriptions",
        verbose_name=_("Plan"),
    )

    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    is_blocked = models.BooleanField(
        _("Is Blocked"),
        default=False,
        help_text=_("If true, all tenant access is suspended regardless of plan status."),
    )

    start_date = models.DateTimeField(_("Start Date"), auto_now_add=True)
    current_period_end = models.DateTimeField(_("Current Period End"), null=True, blank=True)
    cancel_at_period_end = models.BooleanField(_("Cancel at Period End"), default=False)

    class Meta:
        verbose_name = _("Subscription")
        verbose_name_plural = _("Subscriptions")

    def __str__(self):
        return f"{self.tenant.name} - {self.plan.name} ({self.status})"


class SubscriptionChangeRequest(BaseModel):
    """
    Tracks requests from Business Owners to upgrade or change their subscription tier.
    Requires manual validation by a System Admin.
    """

    class Status(models.TextChoices):
        PENDING = "PENDING", _("Pending Approval")
        APPROVED = "APPROVED", _("Approved")
        REJECTED = "REJECTED", _("Rejected")
        CANCELED = "CANCELED", _("Canceled by User")

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="plan_requests")
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE, verbose_name=_("Target Plan"))

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)

    requested_by = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        null=True,
        related_name="requested_upgrades",
    )
    approved_by = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        null=True,
        related_name="approved_upgrades",
    )

    admin_notes = models.TextField(
        _("Admin Notes"),
        blank=True,
        help_text=_("Forensic notes on financial verification."),
    )

    class Meta:
        verbose_name = _("Subscription Change Request")
        verbose_name_plural = _("Subscription Change Requests")
        ordering = ["-created_at"]

    def __str__(self):
        return f"Request: {self.tenant.name} -> {self.plan.name} ({self.status})"


class SubscriptionPayment(BaseModel):
    """
    Record of manual or automated payments for platform subscription fees.
    """

    class Method(models.TextChoices):
        BANK_TRANSFER = "BANK_TRANSFER", _("Bank Transfer")
        CASH = "CASH", _("Cash")
        MOBILE_MONEY = "MOBILE_MONEY", _("Mobile Money")
        OTHER = "OTHER", _("Other")

    subscription = models.ForeignKey(Subscription, on_delete=models.CASCADE, related_name="payment_history")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="USD")

    method = models.CharField(max_length=30, choices=Method.choices)
    reference = models.CharField(_("Reference #"), max_length=100, blank=True)

    billing_period_start = models.DateTimeField()
    billing_period_end = models.DateTimeField()

    notes = models.TextField(blank=True)

    class Meta:
        verbose_name = _("Subscription Payment")
        verbose_name_plural = _("Subscription Payments")
        ordering = ["-created_at"]

    def __str__(self):
        return f"Payment: {self.subscription.tenant.name} - {self.amount} {self.currency}"
