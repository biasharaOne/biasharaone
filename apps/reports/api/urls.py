from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import DashboardViewSet
from .views import ExportViewSet
from .views import PlatformDashboardViewSet

router = DefaultRouter()
router.register("dashboard", DashboardViewSet, basename="dashboard")
router.register("export", ExportViewSet, basename="export")
router.register("platform", PlatformDashboardViewSet, basename="platform")

app_name = "reports"

urlpatterns = [
    path("", include(router.urls)),
]
