from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from rest_framework import status
from rest_framework import viewsets
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response

from apps.access.permissions import IsSystemAdmin
from apps.billing.api.serializers import SubscriptionOverviewSerializer
from apps.billing.api.serializers import SubscriptionPlanSerializer
from apps.billing.models.subscription import Subscription
from apps.billing.models.subscription import SubscriptionPlan
from apps.core.cache import biashara_cache_page


class SystemPlanViewSet(viewsets.ModelViewSet):
    """
    CRUD for Subscription Plans. Global access for System Admins.
    """

    queryset = SubscriptionPlan.objects.all().order_by("price_monthly")
    serializer_class = SubscriptionPlanSerializer
    permission_classes = [IsSystemAdmin]
    lookup_field = "slug"
    filterset_fields = ["is_active", "is_public", "is_deleted"]
    search_fields = ["name", "slug", "description"]
    ordering_fields = ["price_monthly", "name", "created_at"]
    ordering = ["price_monthly"]

    @method_decorator(biashara_cache_page(60 * 60 * 24))  # 24 hours
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @method_decorator(biashara_cache_page(60 * 60 * 24))  # 24 hours
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)


class SystemSubscriptionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Overview of all tenant subscriptions for System Admins.
    """

    queryset = Subscription.objects.all().select_related("tenant", "plan").order_by("-start_date")
    serializer_class = SubscriptionOverviewSerializer
    permission_classes = [IsSystemAdmin]
    filterset_fields = ["status", "plan", "is_blocked"]
    search_fields = ["tenant__name", "plan__name", "tenant__subdomain"]
    ordering_fields = ["start_date", "current_period_end"]
    ordering = ["-start_date"]


class SystemSubscriptionCancellationAPIView(GenericAPIView):
    """
    Cancel a tenant's subscription.
    """

    permission_classes = [IsSystemAdmin]

    def post(self, request, pk, *args, **kwargs):
        subscription = get_object_or_404(Subscription, pk=pk)
        subscription.status = Subscription.Status.CANCELED
        subscription.save()
        return Response(status=status.HTTP_204_NO_CONTENT)
