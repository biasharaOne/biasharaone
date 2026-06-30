from rest_framework import serializers

from apps.products.models import Product
from apps.products.models import ProductImage
from apps.products.models import ProductVariant


class ProductImageSerializer(serializers.ModelSerializer):
    """
    Serializer for product images with placeholder URL support.
    """

    url = serializers.CharField(source="image_url", read_only=True)

    class Meta:
        model = ProductImage
        fields = ["id", "image", "url", "alt_text", "is_feature", "order"]


class ProductVariantSerializer(serializers.ModelSerializer):
    """
    Detailed variant serializer including attribute values and specific pricing.
    """

    attributes_display: serializers.StringRelatedField = serializers.StringRelatedField(
        source="attributes",
        many=True,
        read_only=True,
    )
    images = ProductImageSerializer(many=True, read_only=True)

    class Meta:
        model = ProductVariant
        fields: list[str] = [
            "id",
            "sku",
            "barcode",
            "price",
            "compare_at_price",
            "cost_price",
            "stock_quantity",
            "low_stock_threshold",
            "unit_of_measure",
            "weight",
            "attributes",
            "attributes_display",
            "images",
            "is_active",
        ]


class ProductSerializer(serializers.ModelSerializer):
    """
    The main product blueprint serializer.
    Nests variants and categories for a complete representation.
    """

    variants = ProductVariantSerializer(many=True, read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    category_name = serializers.ReadOnlyField(source="category.name")

    class Meta:
        model = Product
        fields = [
            "id",
            "category",
            "category_name",
            "name",
            "slug",
            "description",
            "brand",
            "is_active",
            "variants",
            "images",
            "created_at",
        ]
        read_only_fields = ["id", "slug", "created_at"]
