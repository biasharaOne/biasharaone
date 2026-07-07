from rest_framework import viewsets

from apps.core.api.mixins import CapabilityPermissionMixin
from apps.core.api.views import TenantScopedViewSet
from apps.finance.models import DebtRecord
from apps.finance.models import Expense
from apps.finance.models import ExpenseCategory

from .serializers import DebtRecordSerializer
from .serializers import ExpenseCategorySerializer
from .serializers import ExpenseSerializer


class DebtRecordViewSet(TenantScopedViewSet, viewsets.ReadOnlyModelViewSet):
    """
    Audit view of all debt transactions across all customers.
    """

    serializer_class = DebtRecordSerializer
    queryset = DebtRecord.objects.all().select_related("customer", "user")
    filterset_fields = ["customer", "type", "user"]
    search_fields = ["customer__name", "reference", "metadata"]
    ordering_fields = ["amount", "created_at"]
    ordering = ["-created_at"]


class ExpenseCategoryViewSet(CapabilityPermissionMixin, TenantScopedViewSet, viewsets.ModelViewSet):
    """
    Manage expense categories.
    """

    serializer_class = ExpenseCategorySerializer
    queryset = ExpenseCategory.objects.all()
    filterset_fields = ["is_active"]
    search_fields = ["name", "description"]
    ordering = ["name"]

    capability_map = {
        "list": "expenses.view",
        "retrieve": "expenses.view",
        "create": "expenses.manage",
        "update": "expenses.manage",
        "partial_update": "expenses.manage",
        "destroy": "expenses.manage",
    }


class ExpenseViewSet(CapabilityPermissionMixin, TenantScopedViewSet, viewsets.ModelViewSet):
    """
    Manage daily expenses.
    """

    serializer_class = ExpenseSerializer
    queryset = Expense.objects.all().select_related("category", "recorded_by")
    filterset_fields = ["category", "date", "recorded_by"]
    search_fields = ["description", "category__name"]
    ordering_fields = ["date", "amount", "created_at"]
    ordering = ["-date", "-created_at"]

    capability_map = {
        "list": "expenses.view",
        "retrieve": "expenses.view",
        "create": "expenses.manage",
        "update": "expenses.manage",
        "partial_update": "expenses.manage",
        "destroy": "expenses.manage",
    }

    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)
