from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import SyncSessionViewSet

app_name = "sync"

router = DefaultRouter()
router.register(r"sessions", SyncSessionViewSet, basename="sync-session")

urlpatterns = [
    path("", include(router.urls)),
]
