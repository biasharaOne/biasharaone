from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import StockAdjustmentAPIView
from .views import StockMovementViewSet
from .views import StockReceiptAPIView
from .views import StockTransferAPIView
from .views import StockViewSet
from .views import WarehouseViewSet

router = DefaultRouter()
router.register("warehouses", WarehouseViewSet, basename="warehouse")
router.register("stocks", StockViewSet, basename="stock")
router.register("movements", StockMovementViewSet, basename="movement")

app_name = "inventory"
urlpatterns = [
    path("actions/receipts/", StockReceiptAPIView.as_view(), name="action-receive-stock"),
    path("actions/transfers/", StockTransferAPIView.as_view(), name="action-transfer-stock"),
    path("actions/adjustments/", StockAdjustmentAPIView.as_view(), name="action-adjust-stock"),
    path("", include(router.urls)),
]
