from rest_framework import serializers

from apps.billing.models.subscription import Subscription
from apps.billing.models.subscription import SubscriptionChangeRequest
from apps.billing.models.subscription import SubscriptionPayment
from apps.billing.models.subscription import SubscriptionPlan
from apps.tenants.models.tenant import Tenant
from apps.users.api.serializers import UserSerializer


class SimplePlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionPlan
        fields = ["id", "name", "slug", "price_monthly", "currency"]


class SimpleTenantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tenant
        fields = ["id", "name", "subdomain"]


class SubscriptionSerializer(serializers.ModelSerializer):
    tenant = SimpleTenantSerializer(read_only=True)
    plan = SimplePlanSerializer(read_only=True)

    class Meta:
        model = Subscription
        fields = [
            "id",
            "tenant",
            "plan",
            "status",
            "is_blocked",
            "start_date",
            "current_period_end",
            "cancel_at_period_end",
        ]


class SubscriptionChangeRequestSerializer(serializers.ModelSerializer):
    tenant = SimpleTenantSerializer(read_only=True)
    plan_detail = SimplePlanSerializer(source="plan", read_only=True)
    requested_by_detail = UserSerializer(source="requested_by", read_only=True)
    approved_by_detail = UserSerializer(source="approved_by", read_only=True)

    class Meta:
        model = SubscriptionChangeRequest
        fields = [
            "id",
            "tenant",
            "plan",
            "plan_detail",
            "status",
            "requested_by",
            "requested_by_detail",
            "approved_by",
            "approved_by_detail",
            "admin_notes",
            "created_at",
        ]
        read_only_fields = ["status", "requested_by", "approved_by"]


class SubscriptionPaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionPayment
        fields = [
            "id",
            "subscription",
            "amount",
            "currency",
            "method",
            "reference",
            "billing_period_start",
            "billing_period_end",
            "notes",
            "created_at",
        ]
