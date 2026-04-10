from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import WarehouseViewSet, StockViewSet, StockMovementViewSet, StockActionViewSet

router = DefaultRouter()
router.register("warehouses", WarehouseViewSet, basename="warehouse")
router.register("stocks", StockViewSet, basename="stock")
router.register("movements", StockMovementViewSet, basename="movement")
router.register("actions", StockActionViewSet, basename="action")

app_name = "inventory"
urlpatterns = [
    path("", include(router.urls)),
]
