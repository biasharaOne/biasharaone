from datetime import timedelta

from django.db.models import Count
from django.db.models import DecimalField
from django.db.models import F
from django.db.models import Q
from django.db.models import Sum
from django.db.models import Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from apps.customers.models import Customer
from apps.finance.models import DebtRecord
from apps.inventory.models import Stock
from apps.payments.models import Payment
from apps.payments.services.currency_service import CurrencyService
from apps.products.models import Category
from apps.products.models import ProductVariant
from apps.sales.models import Sale
from apps.sales.models import SaleItem

COMPLETED_SALE_STATUSES = [Sale.SaleStatus.PAID, Sale.SaleStatus.FULFILLED]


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
                status__in=COMPLETED_SALE_STATUSES,
            ).aggregate(total=Sum("total_amount"))["total"]
            or 0
        )

        monthly_sales = (
            Sale.objects.filter(
                tenant=tenant,
                created_at__gte=thirty_days_ago,
                status__in=COMPLETED_SALE_STATUSES,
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
                status=Payment.PaymentStatus.PENDING,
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
                status__in=COMPLETED_SALE_STATUSES,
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
                    status__in=COMPLETED_SALE_STATUSES,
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
        Aggregates multi-warehouse stock levels from the Stock model.
        """
        # 1. Base Query
        variants = ProductVariant.objects.filter(product__tenant=tenant, is_active=True)

        # 2. Annotate variants with aggregate stock and threshold across warehouses
        variants_annotated = variants.annotate(
            total_stock=Coalesce(Sum("stocks__quantity"), Value(0, output_field=DecimalField())),
            threshold=Coalesce(Sum("stocks__low_stock_threshold"), Value(5)),
        )

        total_items = variants.count()
        out_of_stock = sum(1 for v in variants_annotated if getattr(v, "total_stock", 0) <= 0)
        low_stock = sum(1 for v in variants_annotated if 0 < getattr(v, "total_stock", 0) <= getattr(v, "threshold", 5))
        healthy = total_items - out_of_stock - low_stock

        # Normalize multi-currency stock cost valuations into tenant.base_currency
        base_currency = getattr(tenant, "base_currency", None) or "CDF"
        active_stocks = Stock.objects.filter(tenant=tenant, variant__is_active=True).select_related(
            "variant",
            "variant__product",
            "variant__product__category",
        )

        total_valuation = 0.0
        category_buckets: dict[str, dict] = {}

        for stock_row in active_stocks:
            variant = stock_row.variant
            qty = stock_row.quantity or 0
            cost = variant.cost_price or 0
            cost_currency = variant.cost_price_currency or base_currency
            row_val = float(CurrencyService.convert_to_base(tenant, qty * cost, cost_currency))
            total_valuation += row_val

            cat = variant.product.category
            if cat:
                bucket = category_buckets.setdefault(
                    cat.name,
                    {"name": cat.name, "valuation": 0.0, "variant_ids": set()},
                )
                bucket["valuation"] += row_val
                bucket["variant_ids"].add(variant.id)

        category_stats = sorted(
            [
                {
                    "name": b["name"],
                    "valuation": round(b["valuation"], 2),
                    "item_count": len(b["variant_ids"]),
                }
                for b in category_buckets.values()
            ],
            key=lambda x: x["valuation"],
            reverse=True,
        )

        return {
            "valuation": {
                "total": round(total_valuation, 2),
                "currency": base_currency,
            },
            "health": {
                "total_variants": total_items,
                "out_of_stock": out_of_stock,
                "low_stock": low_stock,
                "healthy": healthy,
            },
            "distribution": category_stats,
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
        profit_data = SaleItem.objects.filter(
            sale__tenant=tenant,
            sale__status__in=COMPLETED_SALE_STATUSES,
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
            Sale.objects.filter(tenant=tenant, status__in=COMPLETED_SALE_STATUSES).aggregate(
                Sum("total_amount"),
            )["total_amount__sum"]
            or 0
        )
        total_payments = (
            Payment.objects.filter(tenant=tenant, status=Payment.PaymentStatus.SUCCESS).aggregate(
                Sum("amount"),
            )["amount__sum"]
            or 0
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
