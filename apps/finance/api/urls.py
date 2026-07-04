from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import DebtRecordViewSet
from .views import ExpenseCategoryViewSet
from .views import ExpenseViewSet

app_name = "finance"

router = DefaultRouter()
router.register(r"debts", DebtRecordViewSet, basename="debt")
router.register(r"expense-categories", ExpenseCategoryViewSet, basename="expense-category")
router.register(r"expenses", ExpenseViewSet, basename="expense")

urlpatterns = [
    path("", include(router.urls)),
]
