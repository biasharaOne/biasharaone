from rest_framework import serializers

from apps.tenants.models import Tenant
from apps.tenants.models import TenantBusinessProfile


class TenantBusinessProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TenantBusinessProfile
        fields = [
            "address",
            "phone",
            "email",
            "tax_id",
            "commerce_reg",
            "logo",
            "website",
        ]


class TenantSerializer(serializers.ModelSerializer):
    business_profile = TenantBusinessProfileSerializer(read_only=True)

    class Meta:
        model = Tenant
        fields = ["id", "name", "subdomain", "is_active", "base_currency", "current_exchange_rate", "business_profile"]
        read_only_fields = ["id", "subdomain"]
