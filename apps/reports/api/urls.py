from django.urls import path

from .views import DashboardAPIView
from .views import DashboardChartAPIView
from .views import DashboardDistributionAPIView
from .views import DashboardCustomerIntelligenceAPIView
from .views import DashboardFinancialsAPIView
from .views import DashboardHomeAPIView
from .views import DashboardInventoryAPIView
from .views import DashboardInventoryIntelligenceAPIView
from .views import DashboardPosZReportAPIView
from .views import DashboardSalesIntelligenceAPIView
from .views import DashboardStaffIntelligenceAPIView
from .views import DashboardSummaryAPIView
from .views import ExportBackupAPIView
from .views import ExportDebtAPIView
from .views import ExportInventoryAPIView
from .views import ExportSalesAPIView
from .views import PlatformDashboardAPIView
from .views import PlatformDashboardSummaryAPIView
from .views import PlatformDashboardTopTenantsAPIView

app_name = "reports"

urlpatterns = [
    # Dashboard
    path("dashboard/", DashboardAPIView.as_view(), name="dashboard-list"),
    path("dashboard/home/", DashboardHomeAPIView.as_view(), name="dashboard-home"),
    path("dashboard/summary/", DashboardSummaryAPIView.as_view(), name="dashboard-summary"),
    path("dashboard/distribution/", DashboardDistributionAPIView.as_view(), name="dashboard-distribution"),
    path("dashboard/chart/", DashboardChartAPIView.as_view(), name="dashboard-chart"),
    path("dashboard/inventory/", DashboardInventoryAPIView.as_view(), name="dashboard-inventory"),
    path("dashboard/inventory-intelligence/", DashboardInventoryIntelligenceAPIView.as_view(), name="dashboard-inventory-intelligence"),
    path("dashboard/financials/", DashboardFinancialsAPIView.as_view(), name="dashboard-financials"),
    path("dashboard/sales-intelligence/", DashboardSalesIntelligenceAPIView.as_view(), name="dashboard-sales-intelligence"),
    path("dashboard/customer-intelligence/", DashboardCustomerIntelligenceAPIView.as_view(), name="dashboard-customer-intelligence"),
    path("dashboard/staff-intelligence/", DashboardStaffIntelligenceAPIView.as_view(), name="dashboard-staff-intelligence"),
    path("dashboard/pos-z-report/", DashboardPosZReportAPIView.as_view(), name="dashboard-pos-z-report"),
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
