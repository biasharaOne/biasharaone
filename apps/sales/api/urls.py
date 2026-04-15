from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import SaleViewSet

router = DefaultRouter()
router.register("", SaleViewSet, basename="sale")

app_name = "sales"
urlpatterns = [
    path("", include(router.urls)),
]
