from django.conf import settings
from django.urls import include, path

# No root routers needed at this level anymore, all apps manage their own.
app_name = "api"
urlpatterns = [
    # Include app-level routers
    path("users/", include("apps.users.api.urls")),
    path("products/", include("apps.products.api.urls")),
    path("inventory/", include("apps.inventory.api.urls")),
    path("customers/", include("apps.customers.api.urls")),
    path("sales/", include("apps.sales.api.urls")),
    path("payments/", include("apps.payments.api.urls")),
    path("reports/", include("apps.reports.api.urls")),
    path("billing/", include("apps.billing.api.urls")),
    path("invoices/", include("apps.invoices.api.urls")),
    path("notifications/", include("apps.notifications.api.urls")),
]
