from rest_framework import serializers

from apps.payments.models import ExchangeRateLog
from apps.payments.models import Payment


class CurrencySerializer(serializers.Serializer):
    code = serializers.CharField()
    name = serializers.CharField()


class ExchangeRateLogSerializer(serializers.ModelSerializer):
    user_name = serializers.ReadOnlyField(source="user.name")

    class Meta:
        model = ExchangeRateLog
        fields = ["id", "from_currency", "to_currency", "rate", "user", "user_name", "created_at"]


class PaymentSerializer(serializers.ModelSerializer):
    user_name = serializers.ReadOnlyField(source="user.name")
    sale_reference = serializers.ReadOnlyField(source="sale.reference")
    customer_name = serializers.ReadOnlyField(source="customer.name")

    class Meta:
        model = Payment
        fields = [
            "id",
            "amount",
            "currency",
            "original_amount",
            "original_currency",
            "exchange_rate",
            "status",
            "payment_method",
            "sale",
            "sale_reference",
            "customer",
            "customer_name",
            "user",
            "user_name",
            "reference",
            "metadata",
            "created_at",
        ]


class ExchangeRateUpdateSerializer(serializers.Serializer):
    rate = serializers.DecimalField(max_digits=12, decimal_places=4)
