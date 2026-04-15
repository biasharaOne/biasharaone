from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.api.mixins import CapabilityPermissionMixin
from apps.core.api.views import TenantScopedViewSet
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


class StockMovementViewSet(TenantScopedViewSet, viewsets.ReadOnlyModelViewSet):
    """
    Audit trail of all inventory changes.
    """

    serializer_class = StockMovementSerializer
    queryset = StockMovement.objects.all().select_related("variant", "user", "from_warehouse", "to_warehouse")
    filterset_fields = ["variant", "type", "user"]


class StockActionViewSet(TenantScopedViewSet):
    serializer_class = StockActionSerializer
    """
    Specialized endpoints for high-integrity inventory operations.
    """

    queryset = Stock.objects.none()  # Required for TenantScopedViewSet base

    @action(detail=False, methods=["post"], url_path="receive")
    def receive_stock(self, request, **kwargs):
        """
        Record incoming goods into a warehouse.
        """
        serializer = StockActionSerializer(data=request.data)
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

    @action(detail=False, methods=["post"], url_path="transfer")
    def transfer_stock(self, request, **kwargs):
        """
        Move stock between warehouses.
        """
        serializer = StockTransferSerializer(data=request.data)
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

        return Response({"message": "Transfer successful"}, status=status.HTTP_200_OK)
