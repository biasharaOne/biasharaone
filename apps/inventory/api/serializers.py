from rest_framework import serializers

from apps.inventory.models import Stock
from apps.inventory.models import StockMovement
from apps.inventory.models import Warehouse
from apps.payments.services.currency_service import CurrencyService
from apps.products.api.serializers import ProductVariantSerializer


class WarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warehouse
        fields = ["id", "name", "code", "address", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]


class StockSerializer(serializers.ModelSerializer):
    variant_details = ProductVariantSerializer(source="variant", read_only=True)
    warehouse_name = serializers.ReadOnlyField(source="warehouse.name")

    class Meta:
        model = Stock
        fields = ["id", "warehouse", "warehouse_name", "variant", "variant_details", "quantity", "last_counted_at"]
        read_only_fields = ["id", "quantity"]


class StockMovementSerializer(serializers.ModelSerializer):
    user_name = serializers.ReadOnlyField(source="user.name")
    variant_sku = serializers.ReadOnlyField(source="variant.sku")
    product_name = serializers.ReadOnlyField(source="variant.product.name")
    barcode = serializers.ReadOnlyField(source="variant.barcode")
    unit_of_measure = serializers.ReadOnlyField(source="variant.unit_of_measure")
    unit_cost = serializers.SerializerMethodField()
    currency = serializers.SerializerMethodField()

    def get_unit_cost(self, obj):
        if obj.unit_cost is not None:
            return obj.unit_cost
        if obj.variant and obj.variant.cost_price is not None:
            return obj.variant.cost_price
        return None

    def get_currency(self, obj):
        if obj.unit_cost is not None and obj.currency:
            return obj.currency
        if obj.variant and obj.variant.cost_price is not None and obj.variant.cost_price_currency:
            return obj.variant.cost_price_currency
        return obj.currency

    class Meta:
        model = StockMovement
        fields = [
            "id",
            "variant",
            "variant_sku",
            "product_name",
            "barcode",
            "unit_of_measure",
            "from_warehouse",
            "to_warehouse",
            "quantity",
            "unit_cost",
            "currency",
            "type",
            "user_name",
            "reference",
            "created_at",
            "metadata",
        ]
        read_only_fields = ["id", "created_at"]


class StockActionSerializer(serializers.Serializer):
    """
    Serializer for performing stock actions (Receipts, Transfers, Adjustments).
    Enforces exchange-rate configuration when a supply currency differs from base_currency.
    """

    variant_id = serializers.UUIDField()
    warehouse_id = serializers.UUIDField()
    quantity = serializers.DecimalField(max_digits=12, decimal_places=3)
    unit_cost = serializers.DecimalField(max_digits=12, decimal_places=2, required=False, allow_null=True)
    currency = serializers.CharField(max_length=3, required=False, allow_blank=True)
    reference = serializers.CharField(required=False, allow_blank=True)
    metadata = serializers.JSONField(required=False, default=dict)

    def validate(self, attrs):
        request = self.context.get("request")
        currency = attrs.get("currency")
        if request and hasattr(request, "user") and getattr(request.user, "tenant", None):
            tenant = request.user.tenant
            if currency and not CurrencyService.has_configured_rate(tenant, currency):
                raise serializers.ValidationError(
                    {
                        "currency": (
                            f"No exchange rate configured for {currency}. "
                            "Please configure its exchange rate in Financial Settings first."
                        )
                    }
                )
        return super().validate(attrs)


class StockTransferSerializer(serializers.Serializer):
    variant_id = serializers.UUIDField()
    from_warehouse_id = serializers.UUIDField()
    to_warehouse_id = serializers.UUIDField()
    quantity = serializers.DecimalField(max_digits=12, decimal_places=3)
    reference = serializers.CharField(required=False, allow_blank=True)
