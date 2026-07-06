from django.utils.decorators import method_decorator
from rest_framework.mixins import CreateModelMixin
from rest_framework.mixins import DestroyModelMixin
from rest_framework.mixins import ListModelMixin
from rest_framework.mixins import RetrieveModelMixin
from rest_framework.mixins import UpdateModelMixin

from apps.billing.api.mixins import QuotaEnforcementMixin
from apps.core.api.mixins import CapabilityPermissionMixin
from apps.core.api.views import TenantScopedViewSet
from apps.core.cache import biashara_cache_page
from apps.products.api.filters import ProductFilter
from apps.products.api.filters import VariantFilter
from apps.products.api.serializers import ProductSerializer
from apps.products.api.serializers import ProductVariantSerializer
from apps.products.models import Product
from apps.products.models import ProductVariant


class ProductViewSet(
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
    ViewSet for managing the product blueprint (template).
    """

    serializer_class = ProductSerializer
    queryset = Product.objects.all().prefetch_related("variants", "variants__attributes", "images")
    lookup_field = "pk"
    filterset_class = ProductFilter
    search_fields = ["name", "brand", "slug"]
    ordering_fields = ["name", "created_at", "updated_at"]
    ordering = ["-created_at"]

    @method_decorator(biashara_cache_page(60 * 60 * 24))  # 24 hours
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @method_decorator(biashara_cache_page(60 * 60 * 24))  # 24 hours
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


class VariantViewSet(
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
    Direct access to SKUs/Variants for inventory management.
    """

    tenant_id_field = "product__tenant"
    serializer_class = ProductVariantSerializer
    queryset = ProductVariant.objects.all().select_related("product").prefetch_related("attributes", "images")
    filterset_class = VariantFilter
    search_fields = ["sku", "barcode"]
    ordering_fields = ["price", "stock_quantity"]

    @method_decorator(biashara_cache_page(60 * 60 * 24))  # 24 hours
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @method_decorator(biashara_cache_page(60 * 60 * 24))  # 24 hours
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
