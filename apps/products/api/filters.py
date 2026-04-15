from django_filters import rest_framework as filters

from apps.products.models import Category
from apps.products.models import Product
from apps.products.models import ProductVariant


class CategoryFilter(filters.FilterSet):
    class Meta:
        model = Category
        fields = {
            "name": ["icontains"],
            "is_active": ["exact"],
            "parent": ["exact"],
        }


class ProductFilter(filters.FilterSet):
    min_price = filters.NumberFilter(field_name="variants__price", lookup_expr="gte")
    max_price = filters.NumberFilter(field_name="variants__price", lookup_expr="lte")
    category_slug = filters.CharFilter(field_name="category__slug", lookup_expr="exact")

    class Meta:
        model = Product
        fields = {
            "name": ["icontains"],
            "brand": ["icontains", "exact"],
            "is_active": ["exact"],
            "category": ["exact"],
        }


class VariantFilter(filters.FilterSet):
    class Meta:
        model = ProductVariant
        fields = {
            "sku": ["exact", "icontains"],
            "barcode": ["exact"],
            "is_active": ["exact"],
            "price": ["gte", "lte"],
            "stock_quantity": ["gte", "lte"],
        }
