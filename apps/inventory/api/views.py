from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from rest_framework import permissions
from rest_framework import status
from rest_framework import viewsets
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response

from apps.core.api.mixins import CapabilityPermissionMixin
from apps.core.api.views import TenantScopedViewSet
from apps.core.cache import biashara_cache_page
from apps.inventory.models import Stock
from apps.inventory.models import StockMovement
from apps.inventory.models import Warehouse
from apps.inventory.services.stock_service import InventoryService
from apps.products.models import ProductVariant

from .serializers import StockActionSerializer
from .serializers import StockMovementSerializer
from .serializers import StockSerializer
from .serializers import StockTransferSerializer
from .serializers import WarehouseSerializer


class WarehouseViewSet(CapabilityPermissionMixin, TenantScopedViewSet, viewsets.ModelViewSet):
    """
    Manage physical warehouses.
    Requires 'inventory.manage' capability for most actions.
    """

    serializer_class = WarehouseSerializer
    queryset = Warehouse.objects.all()
    filterset_fields = ["is_active"]
    search_fields = ["name", "location"]
    ordering_fields = ["name", "created_at"]
    ordering = ["-created_at"]

    @method_decorator(biashara_cache_page(60 * 60))  # 1 hour
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @method_decorator(biashara_cache_page(60 * 60))  # 1 hour
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    def _invalidate_cache(self):
        from apps.core.cache import BiasharaCacheService
        tenant_id = getattr(self.request.user, "tenant_id", None)
        if tenant_id:
            BiasharaCacheService.clear_tenant_cache(tenant_id, "api")

    def perform_create(self, serializer):
        super().perform_create(serializer)
        self._invalidate_cache()

    def perform_update(self, serializer):
        super().perform_update(serializer)
        self._invalidate_cache()

    def perform_destroy(self, instance):
        super().perform_destroy(instance)
        self._invalidate_cache()

    capability_map = {
        "list": "inventory.view",
        "retrieve": "inventory.view",
        "create": "inventory.manage",
        "update": "inventory.manage",
        "partial_update": "inventory.manage",
        "destroy": "inventory.manage",
    }


class StockViewSet(TenantScopedViewSet, viewsets.ReadOnlyModelViewSet):
    """
    Read-only view of current stock levels per warehouse/variant.
    """

    serializer_class = StockSerializer
    queryset = Stock.objects.all().select_related("warehouse", "variant", "variant__product")
    filterset_fields = ["warehouse", "variant", "variant__sku"]
    search_fields = ["variant__product__name", "variant__sku"]
    ordering_fields = ["quantity", "last_counted_at"]
    ordering = ["-quantity"]

    @method_decorator(biashara_cache_page(60 * 60))  # 1 hour
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @method_decorator(biashara_cache_page(60 * 60))  # 1 hour
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)


class StockMovementViewSet(TenantScopedViewSet, viewsets.ReadOnlyModelViewSet):
    """
    Audit trail of all inventory changes.
    """

    serializer_class = StockMovementSerializer
    queryset = StockMovement.objects.all().select_related("variant", "user", "from_warehouse", "to_warehouse")
    filterset_fields = ["variant", "type", "user"]
    search_fields = ["reference", "variant__sku", "variant__product__name"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]


class StockReceiptAPIView(GenericAPIView):
    """
    Record incoming goods into a warehouse.
    """

    serializer_class = StockActionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        variant = get_object_or_404(ProductVariant, id=serializer.validated_data["variant_id"])
        warehouse = get_object_or_404(
            Warehouse,
            id=serializer.validated_data["warehouse_id"],
            tenant=request.user.tenant,
        )

        stock, _movement = InventoryService.update_stock(
            variant=variant,
            warehouse=warehouse,
            quantity_change=serializer.validated_data["quantity"],
            user=request.user,
            movement_type=StockMovement.MovementType.RECEIPT,
            reference=serializer.validated_data.get("reference", ""),
            metadata=serializer.validated_data.get("metadata", {}),
        )

        return Response(StockSerializer(stock).data, status=status.HTTP_201_CREATED)


class StockTransferAPIView(GenericAPIView):
    """
    Move stock between warehouses.
    """

    serializer_class = StockTransferSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        variant = get_object_or_404(ProductVariant, id=serializer.validated_data["variant_id"])
        from_wh = get_object_or_404(
            Warehouse,
            id=serializer.validated_data["from_warehouse_id"],
            tenant=request.user.tenant,
        )
        to_wh = get_object_or_404(
            Warehouse,
            id=serializer.validated_data["to_warehouse_id"],
            tenant=request.user.tenant,
        )

        InventoryService.transfer_stock(
            variant=variant,
            from_warehouse=from_wh,
            to_warehouse=to_wh,
            quantity=serializer.validated_data["quantity"],
            user=request.user,
            reference=serializer.validated_data.get("reference", ""),
        )

        return Response(status=status.HTTP_204_NO_CONTENT)
