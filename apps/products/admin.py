from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import Category
from .models import Product
from .models import ProductImage
from .models import ProductVariant


class CategoryInline(admin.TabularInline):
    model = Category
    extra = 1
    fk_name = "parent"
    fields = ("name", "slug", "is_active", "ordering")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "tenant", "parent", "is_active", "ordering", "deleted_at")
    list_filter = ("tenant", "is_active", "deleted_at")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("id", "created_at", "updated_at", "deleted_at")
    inlines = [CategoryInline]

    def get_queryset(self, request):
        # Override to show soft-deleted categories in the admin interface
        return self.model.all_objects.get_queryset()


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1
    fields = ("sku", "price", "price_currency", "unit_of_measure", "is_active")


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "tenant", "category", "is_active", "created_at")
    list_filter = ("tenant", "category", "is_active")
    search_fields = ("name", "slug", "brand")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("id", "created_at", "updated_at")
    inlines = [ProductImageInline, ProductVariantInline]

    fieldsets = (
        (
            _("General Information"),
            {
                "fields": ("tenant", "category", "name", "slug", "brand", "description"),
            },
        ),
        (
            _("Status"),
            {
                "fields": ("is_active",),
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


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ("sku", "product", "price", "price_currency", "total_stock", "is_active")
    list_filter = ("product__tenant", "is_active", "unit_of_measure")
    search_fields = ("sku", "barcode", "product__name")
    autocomplete_fields = ["product"]
    readonly_fields = ("id", "created_at", "updated_at")

    fieldsets = (
        (
            _("Identity"),
            {
                "fields": ("product", "sku", "barcode"),
            },
        ),
        (
            _("Pricing"),
            {
                "fields": (("price", "price_currency"), ("compare_at_price", "cost_price", "cost_price_currency")),
            },
        ),
        (
            _("Logistics"),
            {
                "fields": ("unit_of_measure", "weight"),
            },
        ),
        (
            _("Attributes"),
            {
                "fields": ("attributes",),
            },
        ),
        (
            _("Configuration"),
            {
                "fields": ("is_active",),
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

    @admin.display(description=_("Total Stock"))
    def total_stock(self, obj):
        from django.db.models import Sum

        total = obj.stocks.aggregate(total=Sum("quantity"))["total"]
        return int(total) if total is not None else 0


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ("product", "is_feature", "order")
    list_filter = ("is_feature", "product__tenant")
    readonly_fields = ("id", "created_at", "updated_at")
