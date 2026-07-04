from rest_framework import serializers

from apps.purchases.models import PurchaseItem
from apps.purchases.models import PurchaseOrder
from apps.purchases.models import Supplier


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = [
            "id",
            "name",
            "phone",
            "email",
            "address",
            "is_active",
            "total_debt",
            "created_at",
        ]
        read_only_fields = ["id", "total_debt", "created_at"]


class PurchaseItemSerializer(serializers.ModelSerializer):
    product_sku = serializers.ReadOnlyField(source="product_variant.sku")
    product_name = serializers.ReadOnlyField(source="product_variant.product.name")

    class Meta:
        model = PurchaseItem
        fields = [
            "id",
            "order",
            "product_variant",
            "product_sku",
            "product_name",
            "quantity",
            "unit_cost",
            "total_cost",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class PurchaseOrderSerializer(serializers.ModelSerializer):
    supplier_name = serializers.ReadOnlyField(source="supplier.name")
    created_by_name = serializers.ReadOnlyField(source="created_by.name")
    items = PurchaseItemSerializer(many=True, read_only=True)

    class Meta:
        model = PurchaseOrder
        fields = [
            "id",
            "supplier",
            "supplier_name",
            "status",
            "order_date",
            "expected_date",
            "total_amount",
            "amount_paid",
            "created_by",
            "created_by_name",
            "notes",
            "items",
            "created_at",
        ]
        read_only_fields = ["id", "total_amount", "amount_paid", "created_by", "created_by_name", "created_at"]
