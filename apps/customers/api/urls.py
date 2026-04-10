from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CustomerViewSet, DebtRecordViewSet

router = DefaultRouter()
router.register("profiles", CustomerViewSet, basename="customer")
router.register("debt-movements", DebtRecordViewSet, basename="debt-movement")

app_name = "customers"
urlpatterns = [
    path("", include(router.urls)),
]
