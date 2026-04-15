from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import InvoiceViewSet

router = DefaultRouter()
router.register("", InvoiceViewSet, basename="invoice")

app_name = "invoices"
urlpatterns = [
    path("", include(router.urls)),
]
