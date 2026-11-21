from rest_framework import serializers

from apps.sync.models import SyncSession


class SyncSessionSerializer(serializers.ModelSerializer):
    device_name = serializers.ReadOnlyField(source="device.name")

    class Meta:
        model = SyncSession
        fields = [
            "id",
            "device",
            "device_name",
            "status",
            "records_pushed",
            "records_pulled",
            "conflicts_detected",
            "started_at",
            "ended_at",
            "error_message",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class SyncSaleItemSerializer(serializers.Serializer):
    id = serializers.UUIDField(required=False)
    variant_id = serializers.UUIDField(required=True)
    warehouse_id = serializers.UUIDField(required=True)
    quantity = serializers.IntegerField(default=1)
    unit_price = serializers.DecimalField(max_digits=12, decimal_places=2)
    subtotal = serializers.DecimalField(max_digits=12, decimal_places=2)


class SyncSaleSerializer(serializers.Serializer):
    id = serializers.UUIDField(required=True)
    customer_id = serializers.UUIDField(required=False, allow_null=True)
    total_amount = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)
    paid_amount = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)
    status = serializers.CharField(default="PAID")
    payment_method = serializers.CharField(default="CASH")
    items = SyncSaleItemSerializer(many=True, required=False, default=list)


class SyncPaymentSerializer(serializers.Serializer):
    id = serializers.UUIDField(required=True)
    sale_id = serializers.UUIDField(required=False, allow_null=True)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    currency = serializers.CharField(default="USD", max_length=3)
    payment_method = serializers.CharField(default="CASH")
    status = serializers.CharField(default="SUCCESS")


class SyncStockMovementSerializer(serializers.Serializer):
    id = serializers.UUIDField(required=True)
    variant_id = serializers.UUIDField(required=True)
    type = serializers.CharField(required=False, default="SALE")
    movement_type = serializers.CharField(required=False, default="SALE")
    quantity = serializers.DecimalField(max_digits=12, decimal_places=3, default=1)
    from_warehouse_id = serializers.UUIDField(required=False, allow_null=True)
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class SyncCustomerSerializer(serializers.Serializer):
    id = serializers.UUIDField(required=True)
    name = serializers.CharField(max_length=255)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")
    email = serializers.EmailField(required=False, allow_blank=True, default="")
    address = serializers.CharField(required=False, allow_blank=True, default="")


class SyncPushPayloadSerializer(serializers.Serializer):
    device_id = serializers.UUIDField(required=False, allow_null=True)
    sales = SyncSaleSerializer(many=True, required=False, default=list)
    payments = SyncPaymentSerializer(many=True, required=False, default=list)
    stock_movements = SyncStockMovementSerializer(many=True, required=False, default=list)
    customers = SyncCustomerSerializer(many=True, required=False, default=list)


class SyncPullQuerySerializer(serializers.Serializer):
    since = serializers.CharField(required=False, allow_blank=True, default="")
    models = serializers.CharField(required=False, allow_blank=True, default="")

    def validate_since(self, value):
        if not value:
            return None
        from django.utils.dateparse import parse_datetime
        cleaned = str(value).strip().replace(" ", "+")
        dt = parse_datetime(cleaned)
        if dt is None:
            raise serializers.ValidationError("Invalid ISO 8601 datetime format for 'since'.")
        return dt

