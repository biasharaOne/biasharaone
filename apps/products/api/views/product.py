from rest_framework import permissions
from rest_framework.mixins import (
    CreateModelMixin,
    DestroyModelMixin,
    ListModelMixin,
    RetrieveModelMixin,
    UpdateModelMixin,
)
from apps.core.api.views import TenantScopedViewSet
from apps.access.permissions import HasCapabilityPermission
from apps.products.models import Product, ProductVariant
from apps.products.api.serializers import ProductSerializer, ProductVariantSerializer
from apps.products.api.filters import ProductFilter, VariantFilter

class ProductViewSet(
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
    
    def get_permissions(self):
        """
        - Any authenticated user can view products.
        - Only users with 'products.manage' can create/update/delete.
        """
        if self.action in ["list", "retrieve"]:
            return [permissions.IsAuthenticated()]
        return [HasCapabilityPermission("products.manage")()]

class VariantViewSet(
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
    serializer_class = ProductVariantSerializer
    queryset = ProductVariant.objects.all().select_related("product").prefetch_related("attributes", "images")
    filterset_class = VariantFilter
    search_fields = ["sku", "barcode"]
    ordering_fields = ["price", "stock_quantity"]
    
    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.IsAuthenticated()]
        return [HasCapabilityPermission("products.manage")()]
