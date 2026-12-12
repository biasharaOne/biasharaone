from rest_framework import viewsets

from apps.core.api.mixins import CapabilityPermissionMixin
from apps.core.api.views import TenantScopedViewSet
from apps.purchases.models import PurchaseItem
from apps.purchases.models import PurchaseOrder
from apps.purchases.models import Supplier

from .serializers import PurchaseItemSerializer
from .serializers import PurchaseOrderSerializer
from .serializers import SupplierSerializer


class SupplierViewSet(CapabilityPermissionMixin, TenantScopedViewSet, viewsets.ModelViewSet):
    """
    Manage suppliers for purchasing.
    """

    serializer_class = SupplierSerializer
    queryset = Supplier.objects.all()
    filterset_fields = ["is_active"]
    search_fields = ["name", "phone", "email"]
    ordering_fields = ["name", "created_at", "total_debt"]
    ordering = ["-created_at"]

    capability_map = {
        "list": "purchases.view",
        "retrieve": "purchases.view",
        "create": "purchases.manage",
        "update": "purchases.manage",
        "partial_update": "purchases.manage",
        "destroy": "purchases.manage",
    }


class PurchaseOrderViewSet(CapabilityPermissionMixin, TenantScopedViewSet, viewsets.ModelViewSet):
    """
    Manage purchase orders from suppliers.
    """

    serializer_class = PurchaseOrderSerializer
    queryset = PurchaseOrder.objects.all().select_related("supplier", "created_by")
    filterset_fields = ["status", "supplier", "order_date"]
    search_fields = ["supplier__name", "notes"]
    ordering_fields = ["order_date", "created_at", "total_amount"]
    ordering = ["-order_date", "-created_at"]

    capability_map = {
        "list": "purchases.view",
        "retrieve": "purchases.view",
        "create": "purchases.manage",
        "update": "purchases.manage",
        "partial_update": "purchases.manage",
        "destroy": "purchases.manage",
    }

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class PurchaseItemViewSet(CapabilityPermissionMixin, TenantScopedViewSet, viewsets.ModelViewSet):
    """
    Manage items within a purchase order.
    """

    serializer_class = PurchaseItemSerializer
    queryset = PurchaseItem.objects.all().select_related("order", "product_variant")
    filterset_fields = ["order", "product_variant"]
    ordering = ["created_at"]

    capability_map = {
        "list": "purchases.view",
        "retrieve": "purchases.view",
        "create": "purchases.manage",
        "update": "purchases.manage",
        "partial_update": "purchases.manage",
        "destroy": "purchases.manage",
    }
