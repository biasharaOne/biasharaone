from django.utils.decorators import method_decorator
from apps.core.cache import boutika_cache_page
from rest_framework import permissions
from rest_framework.mixins import (
    CreateModelMixin,
    DestroyModelMixin,
    ListModelMixin,
    RetrieveModelMixin,
    UpdateModelMixin,
)
from apps.core.api.views import TenantScopedViewSet
from apps.core.api.mixins import CapabilityPermissionMixin
from apps.access.permissions import HasCapabilityPermission
from apps.products.models import Product, ProductVariant
from apps.products.api.serializers import ProductSerializer, ProductVariantSerializer
from apps.products.api.filters import ProductFilter, VariantFilter
from apps.billing.api.mixins import QuotaEnforcementMixin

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
