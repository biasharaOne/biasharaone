from django.shortcuts import get_object_or_404
from rest_framework import permissions
from rest_framework import status
from rest_framework import viewsets
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response
from django.utils.decorators import method_decorator

from apps.core.cache import boutika_cache_page

from apps.access.permissions import HasCapabilityPermission
from apps.core.api.mixins import CapabilityPermissionMixin
from apps.core.api.views import TenantScopedViewSet
from apps.customers.models import Customer
from apps.customers.models import DebtRecord
from apps.customers.services.customer_service import CustomerService

from .serializers import CustomerSerializer
from .serializers import DebtPaymentSerializer
from .serializers import DebtRecordSerializer


class CustomerViewSet(CapabilityPermissionMixin, TenantScopedViewSet, viewsets.ModelViewSet):
    """
    Manage customer profiles.
    Requires 'customers.manage' capability for modifications.
    """

    serializer_class = CustomerSerializer
    queryset = Customer.objects.all()
    filterset_fields = ["is_active"]
    search_fields = ["name", "email", "phone_number"]
    ordering_fields = ["name", "created_at", "total_debt"]
    ordering = ["-created_at"]

    @method_decorator(boutika_cache_page(60 * 60))  # 1 hour
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @method_decorator(boutika_cache_page(60 * 60))  # 1 hour
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    capability_map = {
        "list": "customers.view",
        "retrieve": "customers.view",
        "create": "customers.manage",
        "update": "customers.manage",
        "partial_update": "customers.manage",
        "destroy": "customers.manage",
    }

class CustomerDebtHistoryAPIView(GenericAPIView):
    """
    Retrieve the full debt ledger for a specific customer.
    """
    serializer_class = DebtRecordSerializer
    permission_classes = [permissions.IsAuthenticated, HasCapabilityPermission("customers.view")]

    def get(self, request, pk, *args, **kwargs):
        from typing import cast
        user = cast("BoutikaUser", request.user)
        customer = get_object_or_404(Customer, pk=pk, tenant=user.tenant)
        records = customer.debt_history.all()
        serializer = self.get_serializer(records, many=True)
        return Response(serializer.data)


class CustomerPaymentAPIView(GenericAPIView):
    """
    Record a payment against a customer's debt.
    """
    serializer_class = DebtPaymentSerializer
    permission_classes = [permissions.IsAuthenticated, HasCapabilityPermission("customers.manage")]

    def post(self, request, pk, *args, **kwargs):
        from typing import cast
        user = cast("BoutikaUser", request.user)
        customer = get_object_or_404(Customer, pk=pk, tenant=user.tenant)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        updated_customer, _record = CustomerService.record_payment(
            customer_id=customer.id,
            amount=serializer.validated_data["amount"],
            user=request.user,
            method=serializer.validated_data.get("method", "CASH"),
            reference=serializer.validated_data.get("reference", ""),
        )

        return Response(CustomerSerializer(updated_customer).data, status=status.HTTP_200_OK)


class DebtRecordViewSet(TenantScopedViewSet, viewsets.ReadOnlyModelViewSet):
    """
    Audit view of all debt transactions across all customers.
    """

    serializer_class = DebtRecordSerializer
    queryset = DebtRecord.objects.all().select_related("customer", "user")
    filterset_fields = ["customer", "type", "user"]
    search_fields = ["customer__name", "reference", "notes"]
    ordering_fields = ["amount", "created_at"]
    ordering = ["-created_at"]
