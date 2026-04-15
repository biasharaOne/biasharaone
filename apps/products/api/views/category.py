from django.utils.decorators import method_decorator
from rest_framework.mixins import CreateModelMixin
from rest_framework.mixins import DestroyModelMixin
from rest_framework.mixins import ListModelMixin
from rest_framework.mixins import RetrieveModelMixin
from rest_framework.mixins import UpdateModelMixin

from apps.billing.api.mixins import QuotaEnforcementMixin
from apps.core.api.mixins import CapabilityPermissionMixin
from apps.core.api.views import TenantScopedViewSet
from apps.core.cache import boutika_cache_page
from apps.products.api.filters import CategoryFilter
from apps.products.api.serializers import CategorySerializer
from apps.products.models import Category


class CategoryViewSet(
    QuotaEnforcementMixin,
    CapabilityPermissionMixin,
    TenantScopedViewSet,
    ListModelMixin,
    CreateModelMixin,
    RetrieveModelMixin,
    UpdateModelMixin,
    DestroyModelMixin,
):
    """
    ViewSet for Category model.
    """

    queryset = Category.objects.filter(is_active=True)
    serializer_class = CategorySerializer
    filterset_class = CategoryFilter
    search_fields = ["name", "slug"]
    ordering_fields = ["name", "ordering", "created_at"]

    @method_decorator(boutika_cache_page(60 * 60 * 24))  # 24 hours
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @method_decorator(boutika_cache_page(60 * 60 * 24))  # 24 hours
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    capability_map = {
        "list": "products.view",
        "retrieve": "products.view",
        "create": "products.manage",
        "update": "products.manage",
        "partial_update": "products.manage",
        "destroy": "products.manage",
    }
