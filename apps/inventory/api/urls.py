from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import StockActionViewSet
from .views import StockMovementViewSet
from .views import StockViewSet
from .views import WarehouseViewSet

router = DefaultRouter()
router.register("warehouses", WarehouseViewSet, basename="warehouse")
router.register("stocks", StockViewSet, basename="stock")
router.register("movements", StockMovementViewSet, basename="movement")
router.register("actions", StockActionViewSet, basename="action")

app_name = "inventory"
urlpatterns = [
    path("", include(router.urls)),
]
