from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import TenantViewSet

router = DefaultRouter()
router.register("", TenantViewSet, basename="tenant")

app_name = "tenants"
urlpatterns = [
    path("", include(router.urls)),
]
