from rest_framework import serializers
from apps.billing.models.subscription import SubscriptionPlan, Subscription
from drf_spectacular.utils import extend_schema_field


class SubscriptionPlanSerializer(serializers.ModelSerializer):
    """
    Serializer for managing Subscription Plans from the platform admin perspective.
    Includes forensic count of active subscribers.
    """
    active_subscriptions_count = serializers.SerializerMethodField()

    class Meta:
        model = SubscriptionPlan
        ref_name = "AdminSubscriptionPlan"
        fields = [
            "id", "name", "slug", "description", 
            "price_monthly", "price_yearly", "currency",
            "is_active", "is_public", "trial_days",
            "quotas", "features", "created_at",
            "active_subscriptions_count"
        ]
        read_only_fields = ["id", "created_at"]

    @extend_schema_field(int)
    def get_active_subscriptions_count(self, obj):
        """
        Returns the number of non-deleted subscriptions currently tied to this plan.
        """
        return obj.subscriptions.filter(status=Subscription.Status.ACTIVE).count()

    def validate_slug(self, value):
        """
        Ensures the slug is lowercase and unique.
        """
        value = value.lower()
        if SubscriptionPlan.objects.filter(slug=value).exclude(id=self.instance.id if self.instance else None).exists():
            raise serializers.ValidationError("A plan with this slug already exists.")
        return value

    def validate_price_monthly(self, value):
        """
        Ensures the price is non-negative.
        """
        if value < 0:
            raise serializers.ValidationError("Price cannot be negative.")
        return value
