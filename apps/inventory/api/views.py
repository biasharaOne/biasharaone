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
from apps.inventory.models import InventoryAdjustment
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

    # Removed backend caching. We now rely on frontend caching (e.g. TanStack Query)
    # to distribute the load and ensure the UI is always responsive and accurate.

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
    Caching disabled so stock mutations reflect immediately in UI tables.
    """

    serializer_class = StockSerializer
    queryset = Stock.objects.filter(
        variant__is_deleted=False,
        variant__product__is_deleted=False,
    ).select_related(
        "warehouse",
        "variant",
        "variant__product",
        "variant__product__category",
    )
    filterset_fields = ["warehouse", "variant", "variant__sku"]
    search_fields = ["variant__product__name", "variant__sku", "variant__barcode"]
    ordering_fields = ["quantity", "last_counted_at"]
    ordering = ["-quantity"]


class StockMovementViewSet(TenantScopedViewSet, viewsets.ReadOnlyModelViewSet):
    """
    Audit trail of all inventory changes.
    """

    serializer_class = StockMovementSerializer
    queryset = StockMovement.objects.all().select_related(
        "variant",
        "variant__product",
        "user",
        "from_warehouse",
        "to_warehouse",
    )
    filterset_fields = ["variant", "type", "user"]
    search_fields = ["reference", "variant__sku", "variant__barcode", "variant__product__name"]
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

        base_currency = getattr(request.user.tenant, "base_currency", "CDF") or "CDF"
        stock, _movement = InventoryService.update_stock(
            variant=variant,
            warehouse=warehouse,
            quantity_change=serializer.validated_data["quantity"],
            user=request.user,
            movement_type=StockMovement.MovementType.RECEIPT,
            reference=serializer.validated_data.get("reference", ""),
            metadata=serializer.validated_data.get("metadata", {}),
            unit_cost=serializer.validated_data.get("unit_cost"),
            currency=serializer.validated_data.get("currency") or base_currency,
        )

        return Response(StockSerializer(stock).data, status=status.HTTP_201_CREATED)


class StockAdjustmentAPIView(GenericAPIView):
    """
    Adjust stock for inventory corrections, loss, damage, expired goods, or count discrepancies.
    """

    serializer_class = StockActionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        variant = get_object_or_404(
            ProductVariant,
            id=serializer.validated_data["variant_id"],
            product__tenant=request.user.tenant,
        )
        warehouse = get_object_or_404(
            Warehouse,
            id=serializer.validated_data["warehouse_id"],
            tenant=request.user.tenant,
        )

        base_currency = getattr(request.user.tenant, "base_currency", "CDF") or "CDF"
        unit_cost = serializer.validated_data.get("unit_cost")
        if unit_cost is None:
            unit_cost = variant.cost_price
        currency = serializer.validated_data.get("currency") or variant.cost_price_currency or base_currency

        stock, _movement = InventoryService.update_stock(
            variant=variant,
            warehouse=warehouse,
            quantity_change=serializer.validated_data["quantity"],
            user=request.user,
            movement_type=StockMovement.MovementType.ADJUSTMENT,
            reference=serializer.validated_data.get("reference", ""),
            metadata=serializer.validated_data.get("metadata", {}),
            unit_cost=unit_cost,
            currency=currency,
        )

        reason = serializer.validated_data.get("metadata", {}).get("reason", "CORRECTION")
        notes = serializer.validated_data.get("reference", "")
        InventoryAdjustment.objects.create(
            tenant=request.user.tenant,
            warehouse=warehouse,
            user=request.user,
            variant=variant,
            reason=reason,
            quantity_change=serializer.validated_data["quantity"],
            status="APPROVED",
            notes=notes,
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
