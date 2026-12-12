from drf_spectacular.utils import extend_schema_field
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
    business_profile = serializers.SerializerMethodField()
    subscription = serializers.SerializerMethodField()

    class Meta:
        model = Tenant
        fields = [
            "id",
            "name",
            "subdomain",
            "is_active",
            "base_currency",
            "current_exchange_rate",
            "storage_used_bytes",
            "subscription",
            "business_profile",
            "settings",
            "created_at",
        ]
        read_only_fields = ["id", "subdomain", "created_at"]

    @extend_schema_field(TenantBusinessProfileSerializer)
    def get_business_profile(self, obj):
        """Returns the profile or a default object to prevent frontend crashes."""
        try:
            if hasattr(obj, "business_profile"):
                return TenantBusinessProfileSerializer(obj.business_profile).data
        except Exception:  # noqa: S110
            pass

        return {
            "address": "",
            "phone": "",
            "email": "",
            "tax_id": "",
            "commerce_reg": "",
            "logo": None,
            "website": "",
        }

    @extend_schema_field(dict)
    def get_subscription(self, obj):
        """Returns simplified subscription details if available."""
        if hasattr(obj, "subscription"):
            sub = obj.subscription
            return {
                "plan_name": sub.plan.name,
                "plan_slug": sub.plan.slug,
                "status": sub.status,
                "current_period_end": sub.current_period_end,
            }
        return None
