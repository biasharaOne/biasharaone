from rest_framework import serializers

from apps.customers.models import Customer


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



