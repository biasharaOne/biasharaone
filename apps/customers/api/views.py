from rest_framework import status
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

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

    capability_map = {
        "list": "customers.view",
        "retrieve": "customers.view",
        "create": "customers.manage",
        "update": "customers.manage",
        "partial_update": "customers.manage",
        "destroy": "customers.manage",
        "pay_debt": "customers.manage",
        "debt_history": "customers.view",
    }

    @action(detail=True, methods=["get"], url_path="debt-history")
    def debt_history(self, request, pk=None, **kwargs):
        """
        Retrieve the full debt ledger for a specific customer.
        """
        customer = self.get_object()
        records = customer.debt_history.all()
        serializer = DebtRecordSerializer(records, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["post"], url_path="pay")
    def pay_debt(self, request, pk=None, **kwargs):
        """
        Record a payment against a customer's debt.
        """
        customer = self.get_object()
        serializer = DebtPaymentSerializer(data=request.data)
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
