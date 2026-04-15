from typing import TYPE_CHECKING
from typing import cast

from django.utils.decorators import method_decorator
from rest_framework import permissions
from rest_framework import response
from rest_framework import viewsets
from rest_framework.decorators import action

from apps.billing.api.serializers import SubscriptionOverviewSerializer
from apps.billing.models.subscription import Subscription
from apps.core.cache import boutika_cache_page

if TYPE_CHECKING:
    from apps.users.models.user import User as BoutikaUser


class MySubscriptionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Subscription.objects.none()
    """
    Tenant-level view of their own subscription and usage.
    """

    serializer_class = SubscriptionOverviewSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = cast("BoutikaUser", self.request.user)
        return Subscription.objects.filter(tenant=user.tenant).select_related("plan")

    def get_object(self):
        return self.get_queryset().get()

    @method_decorator(boutika_cache_page(60 * 60))  # 1 hour
    @action(detail=False, methods=["get"])
    def usage(self, request):
        """
        Return current resource usage vs limits.
        """
        subscription = self.get_object()
        plan = subscription.plan
        user = cast("BoutikaUser", request.user)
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
