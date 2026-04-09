from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Category, Attribute, AttributeValue, Product, ProductVariant, ProductImage

@admin.register(Attribute)
class AttributeAdmin(admin.ModelAdmin):
    list_display = ("name", "tenant")
    list_filter = ("tenant",)
    search_fields = ("name",)

@admin.register(AttributeValue)
class AttributeValueAdmin(admin.ModelAdmin):
    list_display = ("attribute", "value")
    list_filter = ("attribute__tenant", "attribute")
    search_fields = ("value",)

class CategoryInline(admin.TabularInline):
    model = Category
    extra = 1
    fk_name = "parent"

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "tenant", "parent", "is_active", "ordering")
    list_filter = ("tenant", "is_active")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [CategoryInline]

class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1

class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "tenant", "category", "is_active")
    list_filter = ("tenant", "category", "is_active")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProductImageInline, ProductVariantInline]

@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ("sku", "product", "price", "stock_quantity", "unit_of_measure", "is_active")
    list_filter = ("product__tenant", "is_active", "unit_of_measure")
    search_fields = ("sku", "barcode", "product__name")
    autocomplete_fields = ["product"]

@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ("product", "is_feature", "order")
    list_filter = ("is_feature", "product__tenant")
