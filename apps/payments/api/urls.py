from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import CurrencyViewSet
from .views import ExchangeRateViewSet
from .views import PaymentViewSet

router = DefaultRouter()
router.register("transactions", PaymentViewSet, basename="transaction")
router.register("exchange-rates", ExchangeRateViewSet, basename="exchange-rate")
router.register("currencies", CurrencyViewSet, basename="currency")

app_name = "payments"
urlpatterns = [
    path("", include(router.urls)),
]
