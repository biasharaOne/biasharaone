from rest_framework import serializers
from apps.sales.models import Sale, SaleItem
from apps.products.models import ProductVariant
from apps.inventory.models import Warehouse

class SaleItemSerializer(serializers.ModelSerializer):
    variant_name = serializers.ReadOnlyField(source="variant.product.name")
    sku = serializers.ReadOnlyField(source="variant.sku")
    warehouse_name = serializers.ReadOnlyField(source="warehouse.name")

    class Meta:
        model = SaleItem
        fields = [
            "id", "variant", "variant_name", "sku", 
            "warehouse", "warehouse_name", "quantity", 
            "unit_price", "subtotal"
        ]

class SaleSerializer(serializers.ModelSerializer):
    items = SaleItemSerializer(many=True, read_only=True)
    customer_name = serializers.ReadOnlyField(source="customer.name")
    cashier_name = serializers.ReadOnlyField(source="user.name")

    class Meta:
        model = Sale
        fields = [
            "id", "customer", "customer_name", "user", "cashier_name",
            "total_amount", "paid_amount", "debt_amount", 
            "payment_method", "status", "reference", 
            "metadata", "created_at", "items"
        ]

# --- Checkout Input Serializers ---

class SaleItemInputSerializer(serializers.Serializer):
    variant_id = serializers.UUIDField()
    warehouse_id = serializers.UUIDField()
    quantity = serializers.DecimalField(max_digits=12, decimal_places=2)
    unit_price = serializers.DecimalField(max_digits=12, decimal_places=2)

class SaleCreateSerializer(serializers.Serializer):
    customer_id = serializers.UUIDField(required=False, allow_null=True)
    items = SaleItemInputSerializer(many=True)
    paid_amount = serializers.DecimalField(max_digits=12, decimal_places=2, default=0)
    payment_method = serializers.ChoiceField(
        choices=Sale.PaymentMethod.choices, 
        default=Sale.PaymentMethod.CASH
    )
    reference = serializers.CharField(required=False, allow_blank=True)
    metadata = serializers.JSONField(required=False, default=dict)

    def validate(self, data):
        """
        Custom validation for debt vs customer.
        """
        # We don't have the final total yet, so we'll do the core validation
        # in the Service, but we can check basic consistency here.
        return data
