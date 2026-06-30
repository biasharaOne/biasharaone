from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import CustomerViewSet, CustomerDebtHistoryAPIView, CustomerPaymentAPIView
from .views import DebtRecordViewSet

router = DefaultRouter()
router.register("profiles", CustomerViewSet, basename="customer")
router.register("debt-movements", DebtRecordViewSet, basename="debt-movement")

app_name = "customers"
urlpatterns = [
    path("profiles/<uuid:pk>/debt-history/", CustomerDebtHistoryAPIView.as_view(), name="customer-debt-history"),
    path("profiles/<uuid:pk>/payments/", CustomerPaymentAPIView.as_view(), name="customer-pay-debt"),
    path("", include(router.urls)),
]
