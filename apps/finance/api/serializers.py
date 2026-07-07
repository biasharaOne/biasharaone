from rest_framework import serializers

from apps.finance.models import DebtRecord
from apps.finance.models import Expense
from apps.finance.models import ExpenseCategory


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


class DebtPaymentSerializer(serializers.Serializer):
    """
    Serializer for recording a debt payment.
    """

    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    method = serializers.ChoiceField(
        choices=["CASH", "AIRTEL_MONEY", "MPESA", "ORANGE_MONEY", "MOMO", "MOBILE_MONEY"],
        default="CASH",
    )
    reference = serializers.CharField(required=False, allow_blank=True)


class ExpenseCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpenseCategory
        fields = ["id", "name", "description", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]


class ExpenseSerializer(serializers.ModelSerializer):
    category_name = serializers.ReadOnlyField(source="category.name")
    recorded_by_name = serializers.ReadOnlyField(source="recorded_by.name")

    class Meta:
        model = Expense
        fields = [
            "id",
            "category",
            "category_name",
            "amount",
            "date",
            "description",
            "recorded_by",
            "recorded_by_name",
            "created_at",
        ]
        read_only_fields = ["id", "recorded_by", "recorded_by_name", "created_at"]
