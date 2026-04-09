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

class ProductViewSet(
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
    
    capability_map = {
        "list": "products.view",
        "retrieve": "products.view",
        "create": "products.manage",
        "update": "products.manage",
        "partial_update": "products.manage",
        "destroy": "products.manage",
    }

class VariantViewSet(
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
    tenant_id_field = "product__tenant_id"
    serializer_class = ProductVariantSerializer
    queryset = ProductVariant.objects.all().select_related("product").prefetch_related("attributes", "images")
    filterset_class = VariantFilter
    search_fields = ["sku", "barcode"]
    ordering_fields = ["price", "stock_quantity"]

    capability_map = {
        "list": "products.view",
        "retrieve": "products.view",
        "create": "products.manage",
        "update": "products.manage",
        "partial_update": "products.manage",
        "destroy": "products.manage",
    }
