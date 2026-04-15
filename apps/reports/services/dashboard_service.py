from datetime import timedelta

from django.db.models import Count
from django.db.models import F
from django.db.models import Q
from django.db.models import Sum
from django.utils import timezone

from apps.customers.models import Customer
from apps.customers.models import DebtRecord
from apps.payments.models import Payment
from apps.products.models import Category
from apps.products.models import ProductVariant
from apps.sales.models import Sale
from apps.sales.models import SaleItem


class DashboardService:
    """
    Business Intelligence service for aggregating platform data into
    actionable dashboard metrics.
    """

    @staticmethod
    def get_summary_metrics(tenant):
        """
        Returns high-level KPI summaries for the current tenant.
        Normalized to the tenant's base currency.
        """
        now = timezone.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        thirty_days_ago = now - timedelta(days=30)

        # 1. Sales Metrics
        today_sales = (
            Sale.objects.filter(
                tenant=tenant,
                created_at__gte=today_start,
                status="COMPLETED",
            ).aggregate(total=Sum("total_amount"))["total"]
            or 0
        )

        monthly_sales = (
            Sale.objects.filter(
                tenant=tenant,
                created_at__gte=thirty_days_ago,
                status="COMPLETED",
            ).aggregate(total=Sum("total_amount"))["total"]
            or 0
        )

        # 2. Financial Metrics
        total_outstanding_debt = (
            Customer.objects.filter(
                tenant=tenant,
            ).aggregate(total=Sum("total_debt"))["total"]
            or 0
        )

        pending_payments = (
            Payment.objects.filter(
                tenant=tenant,
                status="PENDING",
            ).aggregate(total=Sum("amount"))["total"]
            or 0
        )

        # 3. Customer Metrics
        active_customers = Customer.objects.filter(
            tenant=tenant,
            is_active=True,
        ).count()

        return {
            "sales": {
                "today": float(today_sales),
                "last_30_days": float(monthly_sales),
                "currency": tenant.base_currency,
            },
            "financials": {
                "total_debt": float(total_outstanding_debt),
                "pending_payments": float(pending_payments),
            },
            "engagement": {
                "active_customers": active_customers,
            },
        }

    @staticmethod
    def get_sales_distribution(tenant):
        """
        Returns distribution of sales by payment method.
        """
        distribution = (
            Sale.objects.filter(
                tenant=tenant,
                status="COMPLETED",
            )
            .values("payment_method")
            .annotate(
                count=Count("id"),
                total=Sum("total_amount"),
            )
            .order_by("-total")
        )

        return list(distribution)

    @staticmethod
    def get_recent_performance_chart(tenant, days=7):
        """
        Returns daily sales volume for the last X days.
        """
        series = []
        for i in range(days):
            date = timezone.now().date() - timedelta(days=i)
            day_total = (
                Sale.objects.filter(
                    tenant=tenant,
                    status="COMPLETED",
                    created_at__date=date,
                ).aggregate(total=Sum("total_amount"))["total"]
                or 0
            )

            series.append(
                {
                    "date": date.isoformat(),
                    "total": float(day_total),
                },
            )

        return sorted(series, key=lambda x: x["date"])

    @staticmethod
    def get_inventory_analytics(tenant):
        """
        Deep inventory intelligence: valuation, health, and category distribution.
        """
        # 1. Base Query
        variants = ProductVariant.objects.filter(product__tenant=tenant, is_active=True)

        # 2. Aggregations (Valuation & Health)
        stats = variants.aggregate(
            total_items=Count("id"),
            out_of_stock=Count("id", filter=Q(stock_quantity__lte=0)),
            low_stock=Count("id", filter=Q(stock_quantity__gt=0, stock_quantity__lte=F("low_stock_threshold"))),
            total_valuation=Sum(F("stock_quantity") * F("cost_price")),
        )

        # 3. Category Distribution
        category_stats = (
            Category.objects.filter(tenant=tenant)
            .annotate(
                valuation=Sum(F("products__variants__stock_quantity") * F("products__variants__cost_price")),
                item_count=Count("products__variants"),
            )
            .filter(item_count__gt=0)
            .values("name", "valuation", "item_count")
            .order_by("-valuation")
        )

        return {
            "valuation": {
                "total": float(stats["total_valuation"] or 0),
                "currency": tenant.base_currency,
            },
            "health": {
                "total_variants": stats["total_items"],
                "out_of_stock": stats["out_of_stock"],
                "low_stock": stats["low_stock"],
                "healthy": stats["total_items"] - stats["out_of_stock"] - stats["low_stock"],
            },
            "distribution": list(category_stats),
        }

    @staticmethod
    def get_financial_intelligence(tenant):
        """
        Calculates financial health, reconciliation, and debt aging.
        """
        now = timezone.now()

        # 1. Debt Aging
        legacy_15 = now - timedelta(days=15)
        legacy_30 = now - timedelta(days=30)

        aging = DebtRecord.objects.filter(tenant=tenant).aggregate(
            current=Sum("amount", filter=Q(created_at__gte=legacy_15)),
            period_2=Sum("amount", filter=Q(created_at__lt=legacy_15, created_at__gte=legacy_30)),
            overdue=Sum("amount", filter=Q(created_at__lt=legacy_30)),
        )

        # 2. Profitability Analysis
        # Note: Using current cost price as snapshot
        profit_data = SaleItem.objects.filter(
            sale__tenant=tenant,
            sale__status="COMPLETED",
        ).aggregate(
            revenue=Sum("subtotal"),
            calculated_cost=Sum(F("quantity") * F("variant__cost_price")),
        )

        revenue = profit_data["revenue"] or 0
        cost = profit_data["calculated_cost"] or 0
        profit = revenue - cost
        margin = (profit / revenue * 100) if revenue > 0 else 0

        # 3. Reconciliation
        total_sales = (
            Sale.objects.filter(tenant=tenant, status="COMPLETED").aggregate(Sum("total_amount"))["total_amount__sum"]
            or 0
        )
        total_payments = (
            Payment.objects.filter(tenant=tenant, status="COMPLETED").aggregate(Sum("amount"))["amount__sum"] or 0
        )

        return {
            "debt_aging": {
                "0_15_days": float(aging["current"] or 0),
                "16_30_days": float(aging["period_2"] or 0),
                "30p_days": float(aging["overdue"] or 0),
                "currency": tenant.base_currency,
            },
            "profitability": {
                "revenue": float(revenue),
                "gross_profit": float(profit),
                "margin_percentage": round(float(margin), 2),
            },
            "reconciliation": {
                "total_sales": float(total_sales),
                "total_collected": float(total_payments),
                "variance": float(total_sales - total_payments),
            },
        }
