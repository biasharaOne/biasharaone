from rest_framework import serializers

from apps.inventory.models import Stock
from apps.inventory.models import StockMovement
from apps.inventory.models import Warehouse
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

    class Meta:
        model = StockMovement
        fields = [
            "id",
            "variant",
            "variant_sku",
            "from_warehouse",
            "to_warehouse",
            "quantity",
            "type",
            "user_name",
            "reference",
            "created_at",
            "metadata",
        ]
        read_only_fields = ["id", "created_at"]


class StockActionSerializer(serializers.Serializer):
    """
    Serializer for performing stock actions (Receipts, Transfers).
    """

    variant_id = serializers.UUIDField()
    warehouse_id = serializers.UUIDField()
    quantity = serializers.DecimalField(max_digits=12, decimal_places=3)
    reference = serializers.CharField(required=False, allow_blank=True)
    metadata = serializers.JSONField(required=False, default=dict)


class StockTransferSerializer(serializers.Serializer):
    variant_id = serializers.UUIDField()
    from_warehouse_id = serializers.UUIDField()
    to_warehouse_id = serializers.UUIDField()
    quantity = serializers.DecimalField(max_digits=12, decimal_places=3)
    reference = serializers.CharField(required=False, allow_blank=True)
