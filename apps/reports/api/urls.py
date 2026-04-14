from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import DashboardViewSet, ExportViewSet, PlatformDashboardViewSet

router = DefaultRouter()
router.register("dashboard", DashboardViewSet, basename="dashboard")
router.register("export", ExportViewSet, basename="export")
router.register("platform", PlatformDashboardViewSet, basename="platform")

app_name = "reports"

urlpatterns = [
    path("", include(router.urls)),
]
