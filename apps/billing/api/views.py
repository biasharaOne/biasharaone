from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.billing.models.subscription import SubscriptionPlan, Subscription
from .serializers import SubscriptionPlanSerializer, SubscriptionOverviewSerializer
from apps.access.permissions import IsSystemAdmin

class SystemPlanViewSet(viewsets.ModelViewSet):
    """
    CRUD for Subscription Plans. Global access for System Admins.
    """
    queryset = SubscriptionPlan.objects.all().order_by("price_monthly")
    serializer_class = SubscriptionPlanSerializer
    permission_classes = [IsSystemAdmin]
    lookup_field = "slug"

class SystemSubscriptionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Overview of all tenant subscriptions for System Admins.
    """
    queryset = Subscription.objects.all().select_related("tenant", "plan").order_by("-start_date")
    serializer_class = SubscriptionOverviewSerializer
    permission_classes = [IsSystemAdmin]

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None, **kwargs):
        subscription = self.get_object()
        subscription.status = Subscription.Status.CANCELED
        subscription.save()
        return Response({"status": "subscription canceled"})
