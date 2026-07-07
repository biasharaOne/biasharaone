from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import Sale
from .models import SaleItem


class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0
    readonly_fields = ("variant", "warehouse", "quantity", "unit_price", "subtotal", "created_at")

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "user", "total_amount", "currency", "status", "payment_method", "created_at")
    list_filter = ("status", "payment_method", "currency", "tenant", "created_at")
    search_fields = ("reference", "customer__name", "user__first_name", "user__last_name")
    readonly_fields = (
        "id",
        "tenant",
        "customer",
        "user",
        "total_amount",
        "paid_amount",
        "debt_amount",
        "currency",
        "effective_exchange_rate",
        "created_at",
        "updated_at",
    )
    inlines = [SaleItemInline]

    fieldsets = (
        (
            _("Order Context"),
            {
                "fields": ("tenant", "customer", "user", "reference", "status"),
            },
        ),
        (
            _("Financial Summary"),
            {
                "fields": (
                    ("total_amount", "currency"),
                    "effective_exchange_rate",
                    ("paid_amount", "debt_amount"),
                    "payment_method",
                ),
            },
        ),
        (
            _("Audit & Metadata"),
            {
                "classes": ("collapse",),
                "fields": ("id", "metadata", "created_at", "updated_at"),
            },
        ),
    )

    def has_add_permission(self, request):
        return False  # Sales must be created via the POS/Checkout

    def has_delete_permission(self, request, obj=None):
        return False  # Sales ledger must be protected


@admin.register(SaleItem)
class SaleItemAdmin(admin.ModelAdmin):
    pass
