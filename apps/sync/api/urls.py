from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    SyncPullAPIView,
    SyncPushAPIView,
    SyncSessionViewSet,
    SyncStatusAPIView,
)

app_name = "sync"

router = DefaultRouter()
router.register(r"sessions", SyncSessionViewSet, basename="sync-session")

urlpatterns = [
    path("push/", SyncPushAPIView.as_view(), name="sync-push"),
    path("pull/", SyncPullAPIView.as_view(), name="sync-pull"),
    path("status/", SyncStatusAPIView.as_view(), name="sync-status"),
    path("", include(router.urls)),
]
