from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views.category import CategoryViewSet
from .views.product import ProductViewSet
from .views.product import VariantViewSet

router = DefaultRouter()
router.register("categories", CategoryViewSet, basename="category")
router.register("variants", VariantViewSet, basename="variant")
router.register("", ProductViewSet, basename="product")

urlpatterns = [
    path("", include(router.urls)),
]
