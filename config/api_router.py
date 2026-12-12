from django.urls import include
from django.urls import path

from apps.core.api.views import HealthCheckView
from apps.core.api.views import SystemMetricsAPIView
from apps.core.api.views import csrf_token_view
from apps.users.api.views import CashierPinLoginAPIView

# No root routers needed at this level anymore, all apps manage their own.
app_name = "api"
urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="health"),
    path("health/metrics/", SystemMetricsAPIView.as_view(), name="health-metrics"),
    path("csrf/", csrf_token_view, name="csrf"),
    # Route alias for edge POS terminals
    path("auth/cashier-login/", CashierPinLoginAPIView.as_view(), name="cashier-login-root"),
    # Include app-level routers
    path("users/", include("apps.users.api.urls")),
    path("tenants/", include("apps.tenants.api.urls")),
    path("products/", include("apps.products.api.urls")),
    path("inventory/", include("apps.inventory.api.urls")),
    path("customers/", include("apps.customers.api.urls")),
    path("sales/", include("apps.sales.api.urls")),
    path("payments/", include("apps.payments.api.urls")),
    path("reports/", include("apps.reports.api.urls")),
    path("billing/", include("apps.billing.api.urls")),
    path("invoices/", include("apps.invoices.api.urls")),
    path("platform-admin/", include("apps.platform_admin.api.urls")),
    path("notifications/", include("apps.notifications.api.urls")),
    path("finance/", include("apps.finance.api.urls")),
    path("purchases/", include("apps.purchases.api.urls")),
    path("devices/", include("apps.devices.api.urls")),
    path("sync/", include("apps.sync.api.urls")),
]
