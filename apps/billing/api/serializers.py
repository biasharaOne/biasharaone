from rest_framework import serializers
from apps.billing.models.subscription import SubscriptionPlan, Subscription
from apps.tenants.models import Tenant

class SubscriptionPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionPlan
        fields = [
            "id", "name", "slug", "description", "price_monthly",
            "max_products", "allow_images", "restricted_capabilities",
            "created_at", "updated_at"
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

class TenantMinSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tenant
        fields = ["id", "name", "subdomain"]

class SubscriptionOverviewSerializer(serializers.ModelSerializer):
    tenant = TenantMinSerializer(read_only=True)
    plan_name = serializers.CharField(source="plan.name", read_only=True)
    
    class Meta:
        model = Subscription
        fields = [
            "id", "tenant", "plan", "plan_name", "status",
            "start_date", "current_period_end", "cancel_at_period_end"
        ]
        read_only_fields = ["id", "start_date"]
