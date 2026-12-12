from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import PurchaseItemViewSet
from .views import PurchaseOrderViewSet
from .views import SupplierViewSet

app_name = "purchases"

router = DefaultRouter()
router.register(r"suppliers", SupplierViewSet, basename="supplier")
router.register(r"orders", PurchaseOrderViewSet, basename="order")
router.register(r"items", PurchaseItemViewSet, basename="item")

urlpatterns = [
    path("", include(router.urls)),
]
