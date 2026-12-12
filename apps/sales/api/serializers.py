from decimal import Decimal

from rest_framework import serializers

from apps.sales.models import Sale
from apps.sales.models import SaleItem


class SaleItemSerializer(serializers.ModelSerializer):
    variant_name = serializers.ReadOnlyField(source="variant.product.name")
    sku = serializers.ReadOnlyField(source="variant.sku")
    warehouse_name = serializers.ReadOnlyField(source="warehouse.name")

    class Meta:
        model = SaleItem
        fields = [
            "id",
            "variant",
            "variant_name",
            "sku",
            "warehouse",
            "warehouse_name",
            "quantity",
            "unit_price",
            "subtotal",
        ]


class SaleSerializer(serializers.ModelSerializer):
    items = SaleItemSerializer(many=True, read_only=True)
    customer_name = serializers.ReadOnlyField(source="customer.name")
    cashier_name = serializers.ReadOnlyField(source="user.name")
    verification_signature = serializers.SerializerMethodField()
    verification_url = serializers.SerializerMethodField()

    class Meta:
        model = Sale
        fields = [
            "id",
            "customer",
            "customer_name",
            "user",
            "cashier_name",
            "total_amount",
            "paid_amount",
            "debt_amount",
            "currency",
            "effective_exchange_rate",
            "payment_method",
            "status",
            "reference",
            "metadata",
            "created_at",
            "items",
            "verification_signature",
            "verification_url",
        ]

    def get_verification_signature(self, obj: Sale) -> str:
        from apps.invoices.security import InvoiceSecurity

        return InvoiceSecurity.generate_sale_signature(
            sale_id=str(obj.id),
            tenant_id=str(obj.tenant_id),
            total_amount=f"{obj.total_amount:.2f}",
        )

    def get_verification_url(self, obj: Sale) -> str:
        from apps.invoices.security import InvoiceSecurity

        sig = self.get_verification_signature(obj)
        return InvoiceSecurity.build_verification_url("receipt", str(obj.id), sig)


# --- Checkout Input Serializers ---


class SaleItemInputSerializer(serializers.Serializer):
    variant_id = serializers.UUIDField()
    warehouse_id = serializers.UUIDField()
    quantity = serializers.DecimalField(max_digits=12, decimal_places=2)
    unit_price = serializers.DecimalField(max_digits=12, decimal_places=2)


class SaleCreateSerializer(serializers.Serializer):
    customer_id = serializers.UUIDField(required=False, allow_null=True)
    items = SaleItemInputSerializer(many=True)

    # Sale pricing currency
    currency = serializers.CharField(max_length=3, default="USD")

    # Payment details
    paid_amount = serializers.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    paid_amount_currency = serializers.CharField(max_length=3, required=False)  # If different from sale currency

    payment_method = serializers.ChoiceField(
        choices=Sale.PaymentMethod.choices,
        default=Sale.PaymentMethod.CASH,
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
