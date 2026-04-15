from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import ExchangeRateLog
from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "amount", "currency", "payment_method", "status", "sale", "customer", "created_at")
    list_filter = ("status", "currency", "payment_method", "tenant", "created_at")
    search_fields = ("reference", "sale__reference", "customer__name")
    readonly_fields = (
        "id",
        "tenant",
        "amount",
        "currency",
        "original_amount",
        "original_currency",
        "exchange_rate",
        "sale",
        "customer",
        "user",
        "metadata",
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            _("Financial Details"),
            {
                "fields": (
                    "tenant",
                    ("amount", "currency"),
                    ("original_amount", "original_currency"),
                    "exchange_rate",
                ),
            },
        ),
        (
            _("Transaction Context"),
            {
                "fields": ("sale", "customer", "user", "payment_method", "status", "reference"),
            },
        ),
        (
            _("Audit Log"),
            {
                "classes": ("collapse",),
                "fields": ("id", "metadata", "created_at", "updated_at"),
            },
        ),
    )

    def has_add_permission(self, request):
        return False  # Payments should come from POS or Debt settlements

    def has_delete_permission(self, request, obj=None):
        return False  # Ledger integrity


@admin.register(ExchangeRateLog)
class ExchangeRateLogAdmin(admin.ModelAdmin):
    list_display = ("from_currency", "to_currency", "rate", "tenant", "user", "created_at")
    list_filter = ("from_currency", "to_currency", "tenant")
    search_fields = ("tenant__name",)
    readonly_fields = ("id", "from_currency", "to_currency", "rate", "tenant", "user", "created_at", "updated_at")

    def has_add_permission(self, request):
        return False  # Should be created via CurrencyService

    def has_delete_permission(self, request, obj=None):
        return False
