from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import DashboardViewSet, ExportViewSet

router = DefaultRouter()
router.register("dashboard", DashboardViewSet, basename="dashboard")
router.register("export", ExportViewSet, basename="export")

app_name = "reports"

urlpatterns = [
    path("", include(router.urls)),
]
