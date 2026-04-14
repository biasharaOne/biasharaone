from django.utils.decorators import method_decorator
from apps.core.cache import boutika_cache_page
from rest_framework import viewsets, permissions, response
from rest_framework.decorators import action
from apps.billing.models.subscription import Subscription
from apps.billing.api.serializers import SubscriptionOverviewSerializer

class MySubscriptionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Tenant-level view of their own subscription and usage.
    """
    serializer_class = SubscriptionOverviewSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Subscription.objects.filter(tenant=self.request.user.tenant).select_related("plan")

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
        tenant = request.user.tenant
        
        usage_data = {
            "products": {
                "used": tenant.products.count(),
                "limit": plan.max_products,
                "percentage": (tenant.products.count() / plan.max_products * 100) if plan.max_products > 0 else 0
            },
            "images_allowed": plan.allow_images,
        }
        
        return response.Response(usage_data)
