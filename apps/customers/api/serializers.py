from rest_framework import serializers

from apps.customers.models import Customer
from apps.customers.models import DebtRecord


class DebtRecordSerializer(serializers.ModelSerializer):
    user_name = serializers.ReadOnlyField(source="user.name")
    customer_name = serializers.ReadOnlyField(source="customer.name")
    customer_phone = serializers.ReadOnlyField(source="customer.phone")

    class Meta:
        model = DebtRecord
        fields = [
            "id",
            "customer",
            "customer_name",
            "customer_phone",
            "amount",
            "type",
            "user_name",
            "reference",
            "metadata",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = [
            "id",
            "name",
            "phone",
            "email",
            "address",
            "credit_limit",
            "total_debt",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "total_debt", "created_at"]


class DebtPaymentSerializer(serializers.Serializer):
    """
    Serializer for recording a debt payment.
    """

    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    method = serializers.ChoiceField(choices=["CASH", "MOMO", "CARD"], default="CASH")
    reference = serializers.CharField(required=False, allow_blank=True)
