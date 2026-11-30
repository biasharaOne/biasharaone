from django.db.models import Sum
from rest_framework import serializers

from apps.products.models import Product
from apps.products.models import ProductImage
from apps.products.models import ProductVariant


class ProductImageSerializer(serializers.ModelSerializer):
    """
    Serializer for product images with placeholder URL support.
    """

    url = serializers.CharField(source="image_url", read_only=True)

    class Meta:  # type: ignore
        model = ProductImage
        fields = ["id", "image", "url", "alt_text", "is_feature", "order"]


class ProductVariantSerializer(serializers.ModelSerializer):
    """
    Detailed variant serializer including attribute values and specific pricing.
    total_stock is a computed field that aggregates quantity from inventory.Stock.
    """

    images = ProductImageSerializer(many=True, read_only=True)
    total_stock = serializers.SerializerMethodField()

    class Meta:  # type: ignore
        model = ProductVariant
        fields: list[str] = [
            "id",
            "product",
            "sku",
            "barcode",
            "price",
            "price_currency",
            "compare_at_price",
            "cost_price",
            "cost_price_currency",
            "unit_of_measure",
            "weight",
            "attributes",
            "images",
            "is_active",
            "total_stock",
        ]
        extra_kwargs = {
            "product": {"required": False, "read_only": True},
        }

    def validate(self, attrs):
        request = self.context.get("request")
        if request and hasattr(request, "tenant") and request.tenant:
            tenant = request.tenant
            base_currency = getattr(tenant, "base_currency", "CDF") or "CDF"

            # Check price_currency exchange rate
            price_curr = attrs.get("price_currency")
            if price_curr and price_curr != base_currency:
                rates = tenant.settings.get("exchange_rates", {}) if getattr(tenant, "settings", None) else {}
                has_rate = (
                    price_curr in rates
                    or (base_currency == "USD" and price_curr == "CDF" and tenant.current_exchange_rate)
                    or (base_currency == "CDF" and price_curr == "USD" and tenant.current_exchange_rate)
                )
                if not has_rate:
                    raise serializers.ValidationError(
                        {
                            "price_currency": (
                                f"No exchange rate configured for {price_curr}. "
                                "Please configure its exchange rate in Financial Settings first."
                            )
                        }
                    )

            # Check cost_price_currency exchange rate
            cost_price = attrs.get("cost_price")
            cost_curr = attrs.get("cost_price_currency")
            if cost_price and cost_price > 0 and cost_curr and cost_curr != base_currency:
                rates = tenant.settings.get("exchange_rates", {}) if getattr(tenant, "settings", None) else {}
                has_rate = (
                    cost_curr in rates
                    or (base_currency == "USD" and cost_curr == "CDF" and tenant.current_exchange_rate)
                    or (base_currency == "CDF" and cost_curr == "USD" and tenant.current_exchange_rate)
                )
                if not has_rate:
                    raise serializers.ValidationError(
                        {
                            "cost_price_currency": (
                                f"No exchange rate configured for {cost_curr}. "
                                "Please configure its exchange rate in Financial Settings first."
                            )
                        }
                    )

        return super().validate(attrs)

    def get_total_stock(self, obj: ProductVariant) -> int:
        """
        Aggregate quantity across all warehouses from inventory.Stock.
        Returns 0 if no stock records exist for this variant.
        """
        total = obj.stocks.aggregate(total=Sum("quantity"))["total"]
        return int(total) if total is not None else 0


class ProductSerializer(serializers.ModelSerializer):
    """
    The main product blueprint serializer.
    Nests variants and categories for a complete representation.
    """

    variants = ProductVariantSerializer(many=True, required=False)
    images = ProductImageSerializer(many=True, read_only=True)
    category_name = serializers.ReadOnlyField(source="category.name")

    class Meta:  # type: ignore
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
            "updated_at",
        ]
        read_only_fields = ["id", "slug", "created_at", "updated_at"]

    def create(self, validated_data):
        variants_data = validated_data.pop("variants", [])
        product = Product.objects.create(**validated_data)
        for variant_data in variants_data:
            ProductVariant.objects.create(product=product, **variant_data)
        return product

    def update(self, instance, validated_data):
        variants_data = validated_data.pop("variants", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if variants_data is not None:
            # We assume frontend sends the full list of variants to keep
            # Existing variants not in the list will be deleted
            existing_variants = {v.id: v for v in instance.variants.all()}
            incoming_ids = [v.get("id") for v in variants_data if v.get("id") is not None]

            # Delete removed variants
            for variant_id, variant in existing_variants.items():
                if variant_id not in incoming_ids:
                    variant.delete()

            # Create or update variants
            for variant_data in variants_data:
                variant_id = variant_data.get("id")
                if variant_id and variant_id in existing_variants:
                    variant = existing_variants[variant_id]
                    for attr, value in variant_data.items():
                        setattr(variant, attr, value)
                    variant.save()
                else:
                    ProductVariant.objects.create(product=instance, **variant_data)

        return instance
