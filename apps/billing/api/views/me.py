from typing import TYPE_CHECKING
from typing import cast

from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from rest_framework import permissions
from rest_framework import response
from rest_framework import viewsets
from rest_framework.generics import GenericAPIView

from apps.billing.api.serializers import SubscriptionOverviewSerializer
from apps.billing.models.subscription import Subscription
from apps.core.cache import biashara_cache_page

if TYPE_CHECKING:
    from apps.users.models.user import User as BiasharaUser


class MySubscriptionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Subscription.objects.none()
    """
    Tenant-level view of their own subscription and usage.
    """

    serializer_class = SubscriptionOverviewSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["status", "is_blocked"]
    search_fields = ["plan__name"]
    ordering_fields = ["start_date"]
    ordering = ["-start_date"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Subscription.objects.none()
        user = cast("BiasharaUser", self.request.user)
        return Subscription.objects.filter(tenant=user.tenant).select_related("plan")

    def get_object(self):
        return self.get_queryset().get()


class MySubscriptionUsageAPIView(GenericAPIView):
    """
    Return current resource usage vs limits.
    """

    permission_classes = [permissions.IsAuthenticated]

    @method_decorator(biashara_cache_page(60 * 60))  # 1 hour
    def get(self, request, *args, **kwargs):
        user = cast("BiasharaUser", request.user)
        subscription = get_object_or_404(Subscription, tenant=user.tenant)
        plan = subscription.plan
        tenant = user.tenant
        assert tenant is not None, "Authenticated user must have a tenant for usage data"

        usage_data = {
            "products": {
                "used": tenant.products.count(),
                "limit": plan.max_products,
                "percentage": (tenant.products.count() / plan.max_products * 100) if plan.max_products > 0 else 0,
            },
            "images_allowed": plan.allow_images,
        }

        return response.Response(usage_data)
