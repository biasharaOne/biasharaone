from datetime import timedelta
from decimal import Decimal

from django.db.models import DecimalField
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
from apps.products.models import ProductVariant
from apps.sales.models import Sale
from apps.sales.models import SaleItem

COMPLETED_SALE_STATUSES = [Sale.SaleStatus.PAID, Sale.SaleStatus.FULFILLED]
ACTIVE_SALE_STATUSES = [
    Sale.SaleStatus.PAID,
    Sale.SaleStatus.FULFILLED,
    Sale.SaleStatus.PARTIALLY_PAID,
    Sale.SaleStatus.PENDING_PAYMENT,
]
WEEKDAY_LABELS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _to_base(tenant, amount, currency) -> float:
    base_currency = getattr(tenant, "base_currency", None) or "CDF"
    src_currency = currency or base_currency
    return float(CurrencyService.convert_to_base(tenant, amount or Decimal("0"), src_currency))


class DashboardService:
    """
    Business Intelligence service for aggregating platform data into
    actionable dashboard metrics, normalized to tenant.base_currency.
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
        base_currency = getattr(tenant, "base_currency", None) or "CDF"

        today_sales_qs = Sale.objects.filter(
            tenant=tenant,
            created_at__gte=today_start,
            status__in=ACTIVE_SALE_STATUSES,
        ).only("total_amount", "currency")
        today_sales = sum(_to_base(tenant, s.total_amount, s.currency) for s in today_sales_qs)

        monthly_sales_qs = Sale.objects.filter(
            tenant=tenant,
            created_at__gte=thirty_days_ago,
            status__in=ACTIVE_SALE_STATUSES,
        ).only("total_amount", "currency")
        monthly_sales = sum(_to_base(tenant, s.total_amount, s.currency) for s in monthly_sales_qs)

        total_outstanding_debt = (
            Customer.objects.filter(tenant=tenant).aggregate(total=Sum("total_debt"))["total"] or 0
        )

        pending_payments_qs = Payment.objects.filter(
            tenant=tenant,
            status=Payment.PaymentStatus.PENDING,
        ).only("amount", "currency")
        pending_payments = sum(_to_base(tenant, p.amount, p.currency) for p in pending_payments_qs)

        active_customers = Customer.objects.filter(tenant=tenant, is_active=True).count()

        return {
            "sales": {
                "today": round(today_sales, 2),
                "last_30_days": round(monthly_sales, 2),
                "currency": base_currency,
            },
            "financials": {
                "total_debt": float(total_outstanding_debt),
                "pending_payments": round(pending_payments, 2),
            },
            "engagement": {
                "active_customers": active_customers,
            },
        }

    @staticmethod
    def get_sales_distribution(tenant):
        """
        Returns distribution of sales by payment method normalized to tenant.base_currency.
        """
        sales_qs = Sale.objects.filter(
            tenant=tenant,
            status__in=ACTIVE_SALE_STATUSES,
        ).only("payment_method", "total_amount", "currency")

        buckets: dict[str, dict] = {}
        for s in sales_qs:
            method = s.payment_method or "CASH"
            bucket = buckets.setdefault(method, {"payment_method": method, "count": 0, "total": 0.0})
            bucket["count"] += 1
            bucket["total"] += _to_base(tenant, s.total_amount, s.currency)

        return sorted(
            [
                {
                    "payment_method": b["payment_method"],
                    "count": b["count"],
                    "total": round(b["total"], 2),
                }
                for b in buckets.values()
            ],
            key=lambda x: x["total"],
            reverse=True,
        )

    @staticmethod
    def get_recent_performance_chart(tenant, days=7):
        """
        Returns daily sales volume for the last X days normalized to tenant.base_currency.
        """
        today = timezone.now().date()
        start_date = today - timedelta(days=max(days - 1, 0))
        daily_totals: dict[str, float] = {
            (start_date + timedelta(days=i)).isoformat(): 0.0 for i in range(days)
        }

        sales_qs = Sale.objects.filter(
            tenant=tenant,
            status__in=ACTIVE_SALE_STATUSES,
            created_at__date__gte=start_date,
        ).only("total_amount", "currency", "created_at")

        for s in sales_qs:
            d_key = s.created_at.date().isoformat()
            if d_key in daily_totals:
                daily_totals[d_key] += _to_base(tenant, s.total_amount, s.currency)

        return [
            {"date": d_key, "total": round(val, 2)}
            for d_key, val in sorted(daily_totals.items())
        ]

    @staticmethod
    def get_inventory_analytics(tenant):
        """
        Deep inventory intelligence: valuation, health, and category distribution.
        Aggregates multi-warehouse stock levels from the Stock model.
        """
        variants = ProductVariant.objects.filter(product__tenant=tenant, is_active=True)

        variants_annotated = variants.annotate(
            total_stock=Coalesce(Sum("stocks__quantity"), Value(0, output_field=DecimalField())),
            threshold=Coalesce(Sum("stocks__low_stock_threshold"), Value(5)),
        )

        total_items = variants.count()
        out_of_stock = sum(1 for v in variants_annotated if getattr(v, "total_stock", 0) <= 0)
        low_stock = sum(
            1
            for v in variants_annotated
            if 0 < getattr(v, "total_stock", 0) <= getattr(v, "threshold", 5)
        )
        healthy = total_items - out_of_stock - low_stock

        base_currency = getattr(tenant, "base_currency", None) or "CDF"
        active_stocks = Stock.objects.filter(
            tenant=tenant,
            variant__is_active=True,
            variant__is_deleted=False,
            variant__product__is_deleted=False,
        ).select_related(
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
        Calculates financial health, reconciliation, and debt aging normalized to tenant.base_currency.
        """
        now = timezone.now()
        base_currency = getattr(tenant, "base_currency", None) or "CDF"

        legacy_15 = now - timedelta(days=15)
        legacy_30 = now - timedelta(days=30)

        aging = DebtRecord.objects.filter(tenant=tenant).aggregate(
            current=Sum("amount", filter=Q(created_at__gte=legacy_15)),
            period_2=Sum("amount", filter=Q(created_at__lt=legacy_15, created_at__gte=legacy_30)),
            overdue=Sum("amount", filter=Q(created_at__lt=legacy_30)),
        )

        items_qs = SaleItem.objects.filter(
            sale__tenant=tenant,
            sale__status__in=ACTIVE_SALE_STATUSES,
        ).select_related("sale", "variant")

        revenue = 0.0
        cost = 0.0
        for item in items_qs:
            sale_curr = item.sale.currency or base_currency
            revenue += _to_base(tenant, item.subtotal, sale_curr)
            if item.variant and item.variant.cost_price:
                cost_curr = item.variant.cost_price_currency or base_currency
                cost += _to_base(tenant, (item.quantity or 0) * item.variant.cost_price, cost_curr)

        profit = revenue - cost
        margin = (profit / revenue * 100) if revenue > 0 else 0.0

        sales_qs = Sale.objects.filter(tenant=tenant, status__in=ACTIVE_SALE_STATUSES).only(
            "total_amount",
            "currency",
        )
        total_sales = sum(_to_base(tenant, s.total_amount, s.currency) for s in sales_qs)

        payments_qs = Payment.objects.filter(
            tenant=tenant,
            status=Payment.PaymentStatus.SUCCESS,
        ).only("amount", "currency")
        total_payments = sum(_to_base(tenant, p.amount, p.currency) for p in payments_qs)

        return {
            "debt_aging": {
                "0_15_days": float(aging["current"] or 0),
                "16_30_days": float(aging["period_2"] or 0),
                "30p_days": float(aging["overdue"] or 0),
                "currency": base_currency,
            },
            "profitability": {
                "revenue": round(revenue, 2),
                "gross_profit": round(profit, 2),
                "margin_percentage": round(float(margin), 2),
            },
            "reconciliation": {
                "total_sales": round(total_sales, 2),
                "total_collected": round(total_payments, 2),
                "variance": round(total_sales - total_payments, 2),
            },
        }

    @staticmethod
    def get_sales_intelligence(tenant, days: int = 30):
        """
        Comprehensive sales study & 7-day forecast for local merchants:
        - Period summary + comparison vs previous period
        - Daily revenue / collected / credit series + 7-day weighted projection
        - Peak days of week & peak hours of day
        - Payment method & currency breakdown
        - Top 10 selling products with estimated profit & margin
        """
        days = max(1, min(days, 365))
        base_currency = getattr(tenant, "base_currency", None) or "CDF"
        today = timezone.now().date()
        start_date = today - timedelta(days=days - 1)
        prev_start_date = start_date - timedelta(days=days)

        current_sales = list(
            Sale.objects.filter(
                tenant=tenant,
                status__in=ACTIVE_SALE_STATUSES,
                created_at__date__gte=start_date,
                created_at__date__lte=today,
            ).only(
                "id",
                "total_amount",
                "paid_amount",
                "debt_amount",
                "currency",
                "payment_method",
                "created_at",
            )
        )

        prev_sales = list(
            Sale.objects.filter(
                tenant=tenant,
                status__in=ACTIVE_SALE_STATUSES,
                created_at__date__gte=prev_start_date,
                created_at__date__lt=start_date,
            ).only("total_amount", "currency")
        )

        # Daily series skeleton
        daily_map: dict[str, dict] = {
            (start_date + timedelta(days=i)).isoformat(): {
                "date": (start_date + timedelta(days=i)).isoformat(),
                "revenue": 0.0,
                "collected": 0.0,
                "credit": 0.0,
                "orders": 0,
            }
            for i in range(days)
        }
        weekday_map: dict[int, dict] = {
            idx: {"day": label, "revenue": 0.0, "orders": 0}
            for idx, label in enumerate(WEEKDAY_LABELS)
        }
        hour_map: dict[int, dict] = {
            h: {"hour": f"{h:02d}h", "revenue": 0.0, "orders": 0} for h in range(24)
        }
        method_map: dict[str, dict] = {}
        currency_map: dict[str, dict] = {}

        revenue_total = 0.0
        collected_total = 0.0
        credit_total = 0.0

        for s in current_sales:
            src_curr = s.currency or base_currency
            rev = _to_base(tenant, s.total_amount, src_curr)
            paid = _to_base(tenant, s.paid_amount, src_curr)
            debt = _to_base(tenant, s.debt_amount, src_curr)

            revenue_total += rev
            collected_total += paid
            credit_total += debt

            dt = timezone.localtime(s.created_at) if timezone.is_aware(s.created_at) else s.created_at
            d_key = dt.date().isoformat()
            if d_key in daily_map:
                daily_map[d_key]["revenue"] += rev
                daily_map[d_key]["collected"] += paid
                daily_map[d_key]["credit"] += debt
                daily_map[d_key]["orders"] += 1

            wd = dt.weekday()
            weekday_map[wd]["revenue"] += rev
            weekday_map[wd]["orders"] += 1

            hr = dt.hour
            hour_map[hr]["revenue"] += rev
            hour_map[hr]["orders"] += 1

            method = s.payment_method or "CASH"
            m_bucket = method_map.setdefault(method, {"method": method, "count": 0, "total": 0.0})
            m_bucket["count"] += 1
            m_bucket["total"] += rev

            c_bucket = currency_map.setdefault(
                src_curr,
                {"currency": src_curr, "count": 0, "original_total": 0.0, "base_total": 0.0},
            )
            c_bucket["count"] += 1
            c_bucket["original_total"] += float(s.total_amount or 0)
            c_bucket["base_total"] += rev

        prev_revenue = sum(_to_base(tenant, ps.total_amount, ps.currency) for ps in prev_sales)
        growth_pct = (
            ((revenue_total - prev_revenue) / prev_revenue) * 100.0 if prev_revenue > 0 else 0.0
        )
        orders_count = len(current_sales)
        avg_basket = revenue_total / orders_count if orders_count > 0 else 0.0
        collection_rate_pct = (collected_total / revenue_total) * 100.0 if revenue_total > 0 else 0.0

        daily_series = [
            {
                "date": v["date"],
                "revenue": round(v["revenue"], 2),
                "collected": round(v["collected"], 2),
                "credit": round(v["credit"], 2),
                "orders": v["orders"],
            }
            for v in sorted(daily_map.values(), key=lambda x: x["date"])
        ]

        # 7-day weighted moving average + linear trend forecast
        recent_vals = [d["revenue"] for d in daily_series[-min(14, len(daily_series)) :]]
        if recent_vals:
            weights = list(range(1, len(recent_vals) + 1))
            weighted_avg = sum(v * w for v, w in zip(recent_vals, weights)) / sum(weights)
            first_half = sum(recent_vals[: max(1, len(recent_vals) // 2)]) / max(
                1, len(recent_vals) // 2
            )
            second_half = sum(recent_vals[len(recent_vals) // 2 :]) / max(
                1, len(recent_vals) - len(recent_vals) // 2
            )
            daily_slope = (second_half - first_half) / max(1, len(recent_vals))
        else:
            weighted_avg = 0.0
            daily_slope = 0.0

        forecast_series = [
            {
                "date": (today + timedelta(days=i)).isoformat(),
                "forecast": round(max(0.0, weighted_avg + daily_slope * i), 2),
            }
            for i in range(1, 8)
        ]

        # Top 10 selling products in period
        items_qs = SaleItem.objects.filter(
            sale__tenant=tenant,
            sale__status__in=ACTIVE_SALE_STATUSES,
            sale__created_at__date__gte=start_date,
            sale__created_at__date__lte=today,
        ).select_related("sale", "variant", "variant__product")

        product_map: dict[str, dict] = {}
        for item in items_qs:
            variant = item.variant
            if not variant:
                continue
            key = str(variant.id)
            bucket = product_map.setdefault(
                key,
                {
                    "name": variant.product.name if variant.product else variant.sku,
                    "sku": variant.barcode or variant.sku,
                    "units_sold": 0.0,
                    "revenue": 0.0,
                    "cost": 0.0,
                },
            )
            qty = float(item.quantity or 0)
            sale_curr = item.sale.currency or base_currency
            rev = _to_base(tenant, item.subtotal, sale_curr)
            cost_curr = variant.cost_price_currency or base_currency
            cost = _to_base(tenant, (item.quantity or 0) * (variant.cost_price or 0), cost_curr)

            bucket["units_sold"] += qty
            bucket["revenue"] += rev
            bucket["cost"] += cost

        top_products = sorted(
            [
                {
                    "name": b["name"],
                    "sku": b["sku"],
                    "units_sold": round(b["units_sold"], 2),
                    "revenue": round(b["revenue"], 2),
                    "profit": round(b["revenue"] - b["cost"], 2),
                    "margin_pct": round(
                        ((b["revenue"] - b["cost"]) / b["revenue"] * 100.0)
                        if b["revenue"] > 0
                        else 0.0,
                        1,
                    ),
                }
                for b in product_map.values()
            ],
            key=lambda x: x["revenue"],
            reverse=True,
        )[:10]

        by_payment_method = sorted(
            [
                {
                    "method": b["method"],
                    "count": b["count"],
                    "total": round(b["total"], 2),
                    "share_pct": round(
                        (b["total"] / revenue_total * 100.0) if revenue_total > 0 else 0.0,
                        1,
                    ),
                }
                for b in method_map.values()
            ],
            key=lambda x: x["total"],
            reverse=True,
        )

        by_currency = sorted(
            [
                {
                    "currency": b["currency"],
                    "count": b["count"],
                    "original_total": round(b["original_total"], 2),
                    "base_total": round(b["base_total"], 2),
                }
                for b in currency_map.values()
            ],
            key=lambda x: x["base_total"],
            reverse=True,
        )

        return {
            "summary": {
                "days": days,
                "currency": base_currency,
                "revenue": round(revenue_total, 2),
                "prev_revenue": round(prev_revenue, 2),
                "growth_pct": round(growth_pct, 1),
                "orders_count": orders_count,
                "avg_basket": round(avg_basket, 2),
                "collected": round(collected_total, 2),
                "credit_given": round(credit_total, 2),
                "collection_rate_pct": round(collection_rate_pct, 1),
            },
            "daily_series": daily_series,
            "forecast_series": forecast_series,
            "by_weekday": [
                {
                    "day": v["day"],
                    "revenue": round(v["revenue"], 2),
                    "orders": v["orders"],
                }
                for v in weekday_map.values()
            ],
            "by_hour": [
                {
                    "hour": v["hour"],
                    "revenue": round(v["revenue"], 2),
                    "orders": v["orders"],
                }
                for v in hour_map.values()
            ],
            "by_payment_method": by_payment_method,
            "by_currency": by_currency,
            "top_products": top_products,
        }
