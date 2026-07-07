from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import InvoiceDeliveryAPIView
from .views import InvoiceVerificationAPIView
from .views import InvoiceViewSet

router = DefaultRouter()
router.register("", InvoiceViewSet, basename="invoice")

app_name = "invoices"
urlpatterns = [
    path("verifications/", InvoiceVerificationAPIView.as_view(), name="invoice-verify"),
    path("<uuid:pk>/deliveries/", InvoiceDeliveryAPIView.as_view(), name="invoice-send"),
    path("", include(router.urls)),
]
