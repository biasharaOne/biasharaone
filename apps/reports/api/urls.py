from django.urls import path

from .views import (
    DashboardAPIView,
    DashboardSummaryAPIView,
    DashboardDistributionAPIView,
    DashboardChartAPIView,
    DashboardInventoryAPIView,
    DashboardFinancialsAPIView,
    ExportInventoryAPIView,
    ExportDebtAPIView,
    ExportSalesAPIView,
    ExportBackupAPIView,
    PlatformDashboardAPIView,
    PlatformDashboardSummaryAPIView,
    PlatformDashboardTopTenantsAPIView,
)

app_name = "reports"

urlpatterns = [
    # Dashboard
    path("dashboard/", DashboardAPIView.as_view(), name="dashboard-list"),
    path("dashboard/summary/", DashboardSummaryAPIView.as_view(), name="dashboard-summary"),
    path("dashboard/distribution/", DashboardDistributionAPIView.as_view(), name="dashboard-distribution"),
    path("dashboard/chart/", DashboardChartAPIView.as_view(), name="dashboard-chart"),
    path("dashboard/inventory/", DashboardInventoryAPIView.as_view(), name="dashboard-inventory"),
    path("dashboard/financials/", DashboardFinancialsAPIView.as_view(), name="dashboard-financials"),
    
    # Export
    path("export/inventory/", ExportInventoryAPIView.as_view(), name="export-inventory"),
    path("export/debt/", ExportDebtAPIView.as_view(), name="export-debt"),
    path("export/sales/", ExportSalesAPIView.as_view(), name="export-sales"),
    path("export/backup/", ExportBackupAPIView.as_view(), name="export-backup"),
    
    # Platform Admin
    path("platform/", PlatformDashboardAPIView.as_view(), name="platform-list"),
    path("platform/summary/", PlatformDashboardSummaryAPIView.as_view(), name="platform-summary"),
    path("platform/top_tenants/", PlatformDashboardTopTenantsAPIView.as_view(), name="platform-top_tenants"),
]
