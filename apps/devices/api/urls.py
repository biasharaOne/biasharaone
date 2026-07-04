from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import RegisteredDeviceViewSet

app_name = "devices"

router = DefaultRouter()
router.register(r"", RegisteredDeviceViewSet, basename="device")

urlpatterns = [
    path("", include(router.urls)),
]
