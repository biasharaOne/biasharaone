from django.shortcuts import get_object_or_404
from django_fsm import TransitionNotAllowed
from rest_framework import status
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.api.mixins import CapabilityPermissionMixin
from apps.core.api.views import TenantScopedViewSet
from apps.customers.models import Customer
from apps.inventory.models import Warehouse
from apps.products.models import ProductVariant
from apps.sales.models import Sale
from apps.sales.services.sale_service import SaleContext
from apps.sales.services.sale_service import SaleService

from .serializers import SaleCreateSerializer
from .serializers import SaleSerializer


class SaleViewSet(CapabilityPermissionMixin, TenantScopedViewSet, viewsets.ModelViewSet):
    """
    Manage sales transactions.
    Checkout is performed via the 'create' (POST) action.
    """

    serializer_class = SaleSerializer
    queryset = Sale.objects.all().select_related("customer", "user").prefetch_related("items")
    filterset_fields = ["status", "payment_method", "customer", "user"]
    search_fields = ["reference", "customer__name", "customer__phone"]
    ordering_fields = ["total_amount", "created_at"]
    ordering = ["-created_at"]

    capability_map = {
        "list": "sales.view",
        "retrieve": "sales.view",
        "create": "sales.create",
        "update": "sales.manage",
        "partial_update": "sales.manage",
        "destroy": "sales.manage",
    }

    def create(self, request, *args, **kwargs):
        """
        Orchestrated checkout process.
        """
        tenant = getattr(request, "tenant", None) or getattr(request.user, "tenant", None)
        if not tenant:
            return Response(
                {"detail": "No tenant associated with this user."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = SaleCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        # 1. Resolve Objects
        customer = None
        if data.get("customer_id"):
            customer = get_object_or_404(Customer, id=data["customer_id"], tenant=tenant)

        items_prep = []
        for item in data["items"]:
            variant = get_object_or_404(ProductVariant, id=item["variant_id"], product__tenant=tenant)
            warehouse = get_object_or_404(Warehouse, id=item["warehouse_id"], tenant=tenant)

            items_prep.append(
                {
                    "variant": variant,
                    "warehouse": warehouse,
                    "quantity": item["quantity"],
                    "unit_price": item["unit_price"],
                },
            )

        # 2. Call the service to perform the atomic transaction
        ctx = SaleContext(
            tenant=tenant,
            user=request.user,
            items_data=items_prep,
            customer=customer,
            paid_amount=data.get("paid_amount", 0),
            payment_method=data.get("payment_method", "CASH"),
            currency=data.get("currency", "USD"),
            paid_amount_currency=data.get("paid_amount_currency"),
            reference=data.get("reference", ""),
            metadata=data.get("metadata", {}),
        )
        sale = SaleService.process_sale(ctx)

        return Response(SaleSerializer(sale).data, status=status.HTTP_201_CREATED)

    # --- FSM Transitions ---
    @action(detail=True, methods=["post"])
    def submit_for_payment(self, request, pk=None):
        sale = self.get_object()
        try:
            sale.submit_for_payment()
            sale.save()
            return Response({"status": sale.status}, status=status.HTTP_200_OK)
        except TransitionNotAllowed:
            return Response(
                {"detail": "Transition not allowed from current state."},
                status=status.HTTP_400_BAD_REQUEST,
            )

    @action(detail=True, methods=["post"])
    def mark_partially_paid(self, request, pk=None):
        sale = self.get_object()
        try:
            sale.mark_partially_paid()
            sale.save()
            return Response({"status": sale.status}, status=status.HTTP_200_OK)
        except TransitionNotAllowed:
            return Response(
                {"detail": "Transition not allowed from current state."},
                status=status.HTTP_400_BAD_REQUEST,
            )

    @action(detail=True, methods=["post"])
    def mark_paid(self, request, pk=None):
        sale = self.get_object()
        try:
            sale.mark_paid()
            sale.save()
            return Response({"status": sale.status}, status=status.HTTP_200_OK)
        except TransitionNotAllowed:
            return Response(
                {"detail": "Transition not allowed from current state."},
                status=status.HTTP_400_BAD_REQUEST,
            )

    @action(detail=True, methods=["post"])
    def fulfill(self, request, pk=None):
        sale = self.get_object()
        try:
            sale.fulfill()
            sale.save()
            return Response({"status": sale.status}, status=status.HTTP_200_OK)
        except TransitionNotAllowed:
            return Response(
                {"detail": "Transition not allowed from current state."},
                status=status.HTTP_400_BAD_REQUEST,
            )

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        sale = self.get_object()
        try:
            sale.cancel()
            sale.save()
            return Response({"status": sale.status}, status=status.HTTP_200_OK)
        except TransitionNotAllowed:
            return Response(
                {"detail": "Transition not allowed from current state."},
                status=status.HTTP_400_BAD_REQUEST,
            )
