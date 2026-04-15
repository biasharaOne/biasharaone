from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import InventoryAdjustment
from .models import Stock
from .models import StockMovement
from .models import Warehouse


@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "tenant", "is_active", "created_at")
    list_filter = ("tenant", "is_active")
    search_fields = ("name", "code", "address")
    readonly_fields = ("id", "created_at", "updated_at")

    fieldsets = (
        (
            _("Location Info"),
            {
                "fields": ("tenant", "name", "code", "address", "is_active"),
            },
        ),
        (
            _("Audit"),
            {
                "classes": ("collapse",),
                "fields": ("id", "created_at", "updated_at"),
            },
        ),
    )


@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = ("variant_sku", "warehouse", "quantity", "tenant")
    list_filter = ("warehouse", "tenant", "variant__product__category")
    search_fields = ("variant__sku", "variant__barcode", "variant__product__name")
    readonly_fields = ("id", "warehouse", "variant", "quantity", "last_counted_at", "created_at", "updated_at")

    def variant_sku(self, obj):
        return obj.variant.sku

    variant_sku.short_description = _("SKU")

    def has_add_permission(self, request):
        return False  # Stock is managed via movements


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ("type", "variant_sku", "quantity", "from_warehouse", "to_warehouse", "user", "created_at")
    list_filter = ("type", "from_warehouse", "to_warehouse", "tenant", "created_at")
    search_fields = ("reference", "variant__sku", "variant__product__name")
    readonly_fields = (
        "id",
        "tenant",
        "variant",
        "from_warehouse",
        "to_warehouse",
        "quantity",
        "type",
        "unit_cost",
        "currency",
        "user",
        "reference",
        "metadata",
        "created_at",
        "updated_at",
    )

    def variant_sku(self, obj):
        return obj.variant.sku

    variant_sku.short_description = _("SKU")

    def has_add_permission(self, request):
        return False  # Movements should be created via services/API

    def has_delete_permission(self, request, obj=None):
        return False  # Ledger must be immutable


@admin.register(InventoryAdjustment)
class InventoryAdjustmentAdmin(admin.ModelAdmin):
    list_display = ("variant", "warehouse", "reason", "quantity_change", "user", "status", "created_at")
    list_filter = ("reason", "warehouse", "status", "tenant")
    search_fields = ("reason", "variant__sku")
    readonly_fields = ("id", "created_at")

    def has_delete_permission(self, request, obj=None):
        return False
