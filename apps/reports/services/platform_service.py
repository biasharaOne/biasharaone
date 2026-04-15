from django.db.models import Count
from django.db.models import Q
from django.db.models import Sum

from apps.billing.models.subscription import SubscriptionPlan
from apps.sales.models.sale import Sale
from apps.tenants.models.tenant import Tenant


class PlatformDashboardService:
    """
    Service for platform-wide analytics and intelligence.
    Provides aggregated views across all tenants for system administrators.
    """

    @staticmethod
    def get_platform_summary():
        """
        Calculates high-level growth and health metrics for the entire platform.
        """
        # 1. Tenant Overview
        tenant_stats = Tenant.objects.aggregate(
            total=Count("id"),
            active=Count("id", filter=Q(is_active=True)),
        )

        # 2. Financial Overview (Global GMV)
        # Using Sale.total_amount directly - in a real-world multi-currency app,
        # we would convert all to a platform base currency (e.g. USD).
        total_gmv = (
            Sale.objects.filter(status=Sale.SaleStatus.COMPLETED).aggregate(
                total=Sum("total_amount"),
            )["total"]
            or 0
        )

        # 3. Storage Footprint
        total_storage_bytes = (
            Tenant.objects.aggregate(
                total=Sum("storage_used_bytes"),
            )["total"]
            or 0
        )

        # 4. Plan Distribution
        plans = (
            SubscriptionPlan.objects.annotate(
                tenant_count=Count("subscriptions"),
            )
            .values("name", "tenant_count")
            .order_by("-tenant_count")
        )

        return {
            "tenants": {
                "total_count": tenant_stats["total"],
                "active_count": tenant_stats["active"],
                "idle_count": tenant_stats["total"] - tenant_stats["active"],
            },
            "financials": {
                "total_platform_gmv": float(total_gmv),
                "currency": "USD",  # Platform standard
            },
            "usage": {
                "total_storage_bytes": total_storage_bytes,
                "total_storage_mb": round(total_storage_bytes / (1024 * 1024), 2),
            },
            "plans": list(plans),
        }

    @staticmethod
    def get_top_performing_tenants(limit=5):
        """
        Identifies the highest revenue-generating tenants.
        """
        top_tenants = (
            Tenant.objects.annotate(
                revenue=Sum("sales__total_amount", filter=Q(sales__status=Sale.SaleStatus.COMPLETED)),
            )
            .filter(revenue__gt=0)
            .order_by("-revenue")[:limit]
        )

        return [
            {
                "id": t.id,
                "name": t.name,
                "subdomain": t.subdomain,
                "revenue": float(t.revenue or 0),
            }
            for t in top_tenants
        ]
