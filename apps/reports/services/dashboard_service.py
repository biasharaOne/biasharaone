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
from apps.finance.models import Expense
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
    def get_financial_intelligence(tenant, days: int = 30):
        """
        Calculates financial health, P&L (Gross & Net Profit after Expenses),
        expense categories, daily cashflow, reconciliation, and debt aging
        normalized to tenant.base_currency.
        """
        days = max(1, min(days, 365))
        now = timezone.now()
        today = now.date()
        start_date = today - timedelta(days=days - 1)
        base_currency = getattr(tenant, "base_currency", None) or "CDF"

        legacy_15 = now - timedelta(days=15)
        legacy_30 = now - timedelta(days=30)

        aging = DebtRecord.objects.filter(tenant=tenant).aggregate(
            current=Sum("amount", filter=Q(created_at__gte=legacy_15)),
            period_2=Sum("amount", filter=Q(created_at__lt=legacy_15, created_at__gte=legacy_30)),
            overdue=Sum("amount", filter=Q(created_at__lt=legacy_30)),
        )

        # Daily buckets for cashflow chart
        daily_map: dict[str, dict] = {}
        for i in range(days):
            d = start_date + timedelta(days=i)
            key = d.isoformat()
            daily_map[key] = {
                "date": key,
                "revenue": 0.0,
                "cogs": 0.0,
                "expenses": 0.0,
                "net_profit": 0.0,
            }

        items_qs = SaleItem.objects.filter(
            sale__tenant=tenant,
            sale__status__in=ACTIVE_SALE_STATUSES,
            sale__created_at__date__gte=start_date,
        ).select_related("sale", "variant")

        revenue = 0.0
        cogs = 0.0
        for item in items_qs:
            sale_curr = item.sale.currency or base_currency
            rev_val = _to_base(tenant, item.subtotal, sale_curr)
            revenue += rev_val

            cost_val = 0.0
            if item.variant and item.variant.cost_price:
                cost_curr = item.variant.cost_price_currency or base_currency
                cost_val = _to_base(tenant, (item.quantity or 0) * item.variant.cost_price, cost_curr)
                cogs += cost_val

            d_key = item.sale.created_at.date().isoformat()
            if d_key in daily_map:
                daily_map[d_key]["revenue"] += rev_val
                daily_map[d_key]["cogs"] += cost_val

        # Operating expenses in period
        expenses_qs = Expense.objects.filter(
            tenant=tenant,
            date__gte=start_date,
            date__lte=today,
        ).select_related("category")

        operating_expenses = 0.0
        expense_cat_map: dict[str, dict] = {}
        for exp in expenses_qs:
            exp_val = float(exp.amount or 0)
            operating_expenses += exp_val
            cat_name = exp.category.name if exp.category else "Uncategorized"
            bucket = expense_cat_map.setdefault(
                cat_name,
                {"category": cat_name, "amount": 0.0, "count": 0},
            )
            bucket["amount"] += exp_val
            bucket["count"] += 1

            d_key = exp.date.isoformat()
            if d_key in daily_map:
                daily_map[d_key]["expenses"] += exp_val

        gross_profit = revenue - cogs
        gross_margin = (gross_profit / revenue * 100) if revenue > 0 else 0.0
        net_profit = gross_profit - operating_expenses
        net_margin = (net_profit / revenue * 100) if revenue > 0 else 0.0

        cashflow_series = []
        for row in daily_map.values():
            day_net = (row["revenue"] - row["cogs"]) - row["expenses"]
            cashflow_series.append(
                {
                    "date": row["date"],
                    "revenue": round(row["revenue"], 2),
                    "expenses": round(row["expenses"], 2),
                    "net_profit": round(day_net, 2),
                }
            )

        expenses_by_category = sorted(
            [
                {
                    "category": b["category"],
                    "amount": round(b["amount"], 2),
                    "count": b["count"],
                    "pct": round((b["amount"] / operating_expenses * 100) if operating_expenses > 0 else 0.0, 1),
                }
                for b in expense_cat_map.values()
            ],
            key=lambda x: x["amount"],
            reverse=True,
        )

        sales_qs = Sale.objects.filter(
            tenant=tenant,
            status__in=ACTIVE_SALE_STATUSES,
            created_at__date__gte=start_date,
        ).only("total_amount", "currency")
        total_sales = sum(_to_base(tenant, s.total_amount, s.currency) for s in sales_qs)

        payments_qs = Payment.objects.filter(
            tenant=tenant,
            status=Payment.PaymentStatus.SUCCESS,
            created_at__date__gte=start_date,
        ).only("amount", "currency")
        total_payments = sum(_to_base(tenant, p.amount, p.currency) for p in payments_qs)

        top_debtors = [
            {
                "id": str(c.id),
                "name": c.name,
                "phone": c.phone,
                "total_debt": round(float(c.total_debt or 0), 2),
                "credit_limit": round(float(c.credit_limit or 0), 2),
            }
            for c in Customer.objects.filter(
                tenant=tenant,
                total_debt__gt=0,
            ).order_by("-total_debt")[:10]
        ]

        return {
            "days": days,
            "currency": base_currency,
            "debt_aging": {
                "0_15_days": round(float(aging["current"] or 0), 2),
                "16_30_days": round(float(aging["period_2"] or 0), 2),
                "30p_days": round(float(aging["overdue"] or 0), 2),
                "currency": base_currency,
            },
            "profitability": {
                "revenue": round(revenue, 2),
                "cogs": round(cogs, 2),
                "gross_profit": round(gross_profit, 2),
                "margin_percentage": round(float(gross_margin), 2),
                "operating_expenses": round(operating_expenses, 2),
                "net_profit": round(net_profit, 2),
                "net_margin_percentage": round(float(net_margin), 2),
            },
            "reconciliation": {
                "total_sales": round(total_sales, 2),
                "total_collected": round(total_payments, 2),
                "variance": round(total_sales - total_payments, 2),
            },
            "expenses_by_category": expenses_by_category,
            "cashflow_series": cashflow_series,
            "top_debtors": top_debtors,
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

    @staticmethod
    def get_inventory_intelligence(tenant, days: int = 30):
        """
        Deep inventory intelligence for local merchants:
        - Multi-warehouse cost & retail valuation normalized to tenant.base_currency
        - Stock health breakdown (healthy, low_stock, out_of_stock)
        - Category capital distribution
        - Restock urgency table with Days of Cover from recent sales velocity
        - Slow / dead stock table ranked by frozen working capital
        """
        days = max(1, min(days, 365))
        base_currency = getattr(tenant, "base_currency", None) or "CDF"
        today = timezone.now().date()
        start_date = today - timedelta(days=days - 1)

        # Sales velocity per variant over the period
        velocity_rows = (
            SaleItem.objects.filter(
                sale__tenant=tenant,
                sale__status__in=ACTIVE_SALE_STATUSES,
                sale__created_at__date__gte=start_date,
                variant__isnull=False,
            )
            .values("variant_id")
            .annotate(units_sold=Coalesce(Sum("quantity"), Value(0, output_field=DecimalField())))
        )
        sold_map: dict = {row["variant_id"]: float(row["units_sold"] or 0) for row in velocity_rows}

        active_stocks = Stock.objects.filter(
            tenant=tenant,
            variant__is_active=True,
            variant__is_deleted=False,
            variant__product__is_deleted=False,
        ).select_related(
            "warehouse",
            "variant",
            "variant__product",
            "variant__product__category",
        )

        total_cost_val = 0.0
        total_retail_val = 0.0
        warehouse_map: dict[str, dict] = {}
        category_map: dict[str, dict] = {}
        variant_map: dict = {}

        for row in active_stocks:
            variant = row.variant
            qty = float(row.quantity or 0)
            threshold = float(row.low_stock_threshold or 5)
            cost_unit = _to_base(tenant, variant.cost_price or 0, variant.cost_price_currency or base_currency)
            retail_unit = _to_base(tenant, variant.price or 0, variant.price_currency or base_currency)
            row_cost = max(0.0, qty) * cost_unit
            row_retail = max(0.0, qty) * retail_unit

            total_cost_val += row_cost
            total_retail_val += row_retail

            # Warehouse aggregation
            wh_name = row.warehouse.name if row.warehouse else "Default"
            wh_bucket = warehouse_map.setdefault(
                wh_name,
                {
                    "warehouse": wh_name,
                    "total_units": 0.0,
                    "cost_value": 0.0,
                    "retail_value": 0.0,
                    "low_stock": 0,
                    "out_of_stock": 0,
                },
            )
            wh_bucket["total_units"] += qty
            wh_bucket["cost_value"] += row_cost
            wh_bucket["retail_value"] += row_retail
            if qty <= 0:
                wh_bucket["out_of_stock"] += 1
            elif qty <= threshold:
                wh_bucket["low_stock"] += 1

            # Category aggregation
            cat_name = variant.product.category.name if variant.product.category else "Uncategorized"
            cat_bucket = category_map.setdefault(
                cat_name,
                {"name": cat_name, "cost_value": 0.0, "retail_value": 0.0, "units": 0.0, "variant_ids": set()},
            )
            cat_bucket["cost_value"] += row_cost
            cat_bucket["retail_value"] += row_retail
            cat_bucket["units"] += qty
            cat_bucket["variant_ids"].add(variant.id)

            # Variant aggregation across warehouses
            v_bucket = variant_map.setdefault(
                variant.id,
                {
                    "variant_id": str(variant.id),
                    "name": variant.product.name,
                    "sku": variant.sku,
                    "category": cat_name,
                    "unit": variant.unit_of_measure or "Piece",
                    "stock_qty": 0.0,
                    "threshold": 0.0,
                    "cost_value": 0.0,
                    "retail_value": 0.0,
                    "sold_units": sold_map.get(variant.id, 0.0),
                },
            )
            v_bucket["stock_qty"] += qty
            v_bucket["threshold"] += threshold
            v_bucket["cost_value"] += row_cost
            v_bucket["retail_value"] += row_retail

        healthy = 0
        low_stock = 0
        out_of_stock = 0
        restock_alerts = []
        slow_movers = []
        frozen_capital_total = 0.0

        for v in variant_map.values():
            qty = v["stock_qty"]
            threshold = v["threshold"]
            sold = v["sold_units"]
            avg_daily = sold / days if days > 0 else 0.0
            days_of_cover = round(qty / avg_daily, 1) if avg_daily > 0 else None

            if qty <= 0:
                out_of_stock += 1
                status = "out_of_stock"
            elif qty <= threshold:
                low_stock += 1
                status = "low_stock"
            else:
                healthy += 1
                status = "healthy"

            if status in ("out_of_stock", "low_stock") or (days_of_cover is not None and days_of_cover < 14):
                restock_alerts.append(
                    {
                        "variant_id": v["variant_id"],
                        "name": v["name"],
                        "sku": v["sku"],
                        "category": v["category"],
                        "unit": v["unit"],
                        "stock_qty": round(qty, 2),
                        "threshold": round(threshold, 2),
                        "avg_daily_units": round(avg_daily, 2),
                        "days_of_cover": days_of_cover,
                        "status": status,
                    }
                )

            if qty > 0 and sold == 0:
                frozen_capital_total += v["cost_value"]
                slow_movers.append(
                    {
                        "variant_id": v["variant_id"],
                        "name": v["name"],
                        "sku": v["sku"],
                        "category": v["category"],
                        "unit": v["unit"],
                        "stock_qty": round(qty, 2),
                        "cost_value": round(v["cost_value"], 2),
                        "retail_value": round(v["retail_value"], 2),
                    }
                )

        # Sort restock alerts: out_of_stock first, then lowest days_of_cover / stock_qty
        restock_alerts.sort(
            key=lambda x: (
                0 if x["status"] == "out_of_stock" else (1 if x["status"] == "low_stock" else 2),
                x["days_of_cover"] if x["days_of_cover"] is not None else 9999,
                x["stock_qty"],
            )
        )
        slow_movers.sort(key=lambda x: x["cost_value"], reverse=True)

        by_warehouse = sorted(
            [
                {
                    "warehouse": w["warehouse"],
                    "total_units": round(w["total_units"], 2),
                    "cost_value": round(w["cost_value"], 2),
                    "retail_value": round(w["retail_value"], 2),
                    "low_stock": w["low_stock"],
                    "out_of_stock": w["out_of_stock"],
                }
                for w in warehouse_map.values()
            ],
            key=lambda x: x["cost_value"],
            reverse=True,
        )

        by_category = sorted(
            [
                {
                    "name": c["name"],
                    "cost_value": round(c["cost_value"], 2),
                    "retail_value": round(c["retail_value"], 2),
                    "units": round(c["units"], 2),
                    "item_count": len(c["variant_ids"]),
                }
                for c in category_map.values()
            ],
            key=lambda x: x["cost_value"],
            reverse=True,
        )

        return {
            "days": days,
            "currency": base_currency,
            "valuation": {
                "cost_value": round(total_cost_val, 2),
                "retail_value": round(total_retail_val, 2),
                "potential_profit": round(total_retail_val - total_cost_val, 2),
                "frozen_capital": round(frozen_capital_total, 2),
            },
            "health": {
                "total_variants": len(variant_map),
                "healthy": healthy,
                "low_stock": low_stock,
                "out_of_stock": out_of_stock,
                "slow_movers_count": len(slow_movers),
            },
            "by_warehouse": by_warehouse,
            "by_category": by_category,
            "restock_alerts": restock_alerts[:15],
            "slow_movers": slow_movers[:15],
        }

    @staticmethod
    def get_customer_intelligence(tenant, days: int = 30):
        """
        Customer & Retention intelligence for local merchants:
        - Registered vs. Walk-in revenue & order share
        - Repeat buyer rate & average customer spend
        - Customer segments (VIP, Repeat, One-Time, Dormant)
        - Daily customer acquisition vs. returning orders trend
        - Top customers by period spend & At-Risk dormant customers
        """
        days = max(1, min(days, 365))
        base_currency = getattr(tenant, "base_currency", None) or "CDF"
        today = timezone.now().date()
        start_date = today - timedelta(days=days - 1)
        dormant_cutoff = today - timedelta(days=30)

        period_sales = Sale.objects.filter(
            tenant=tenant,
            status__in=ACTIVE_SALE_STATUSES,
            created_at__date__gte=start_date,
        ).select_related("customer")

        registered_revenue = 0.0
        walkin_revenue = 0.0
        registered_orders = 0
        walkin_orders = 0

        daily_acq_map: dict[str, dict] = {}
        for i in range(days):
            d = start_date + timedelta(days=i)
            key = d.isoformat()
            daily_acq_map[key] = {"date": key, "new_customers": 0, "registered_orders": 0}

        period_cust_map: dict = {}
        for sale in period_sales:
            rev = _to_base(tenant, sale.total_amount, sale.currency)
            d_key = sale.created_at.date().isoformat()
            if sale.customer_id and sale.customer:
                registered_revenue += rev
                registered_orders += 1
                if d_key in daily_acq_map:
                    daily_acq_map[d_key]["registered_orders"] += 1
                c = sale.customer
                bucket = period_cust_map.setdefault(
                    c.id,
                    {
                        "id": str(c.id),
                        "name": c.name,
                        "phone": c.phone,
                        "orders": 0,
                        "total_spend": 0.0,
                        "total_debt": float(c.total_debt or 0),
                        "last_visit": sale.created_at.date(),
                    },
                )
                bucket["orders"] += 1
                bucket["total_spend"] += rev
                if sale.created_at.date() > bucket["last_visit"]:
                    bucket["last_visit"] = sale.created_at.date()
            else:
                walkin_revenue += rev
                walkin_orders += 1

        # New customers acquired in period
        new_customers_qs = Customer.objects.filter(
            tenant=tenant,
            created_at__date__gte=start_date,
        ).only("id", "created_at")
        new_customers_count = 0
        for cust in new_customers_qs:
            new_customers_count += 1
            d_key = cust.created_at.date().isoformat()
            if d_key in daily_acq_map:
                daily_acq_map[d_key]["new_customers"] += 1

        # All-time customer purchase history for segmentation & dormant detection
        all_cust_sales = Sale.objects.filter(
            tenant=tenant,
            status__in=ACTIVE_SALE_STATUSES,
            customer__isnull=False,
        ).select_related("customer")

        history_map: dict = {}
        for sale in all_cust_sales:
            c = sale.customer
            if not c:
                continue
            rev = _to_base(tenant, sale.total_amount, sale.currency)
            s_date = sale.created_at.date()
            h = history_map.setdefault(
                c.id,
                {
                    "id": str(c.id),
                    "name": c.name,
                    "phone": c.phone,
                    "orders": 0,
                    "historical_spend": 0.0,
                    "last_visit": s_date,
                },
            )
            h["orders"] += 1
            h["historical_spend"] += rev
            if s_date > h["last_visit"]:
                h["last_visit"] = s_date

        vip_count = 0
        repeat_count = 0
        one_time_count = 0
        dormant_count = 0
        at_risk_list = []

        for h in history_map.values():
            is_dormant = h["last_visit"] < dormant_cutoff
            if is_dormant:
                dormant_count += 1
                at_risk_list.append(
                    {
                        "id": h["id"],
                        "name": h["name"],
                        "phone": h["phone"],
                        "orders": h["orders"],
                        "historical_spend": round(h["historical_spend"], 2),
                        "last_visit": h["last_visit"].isoformat(),
                        "days_since_last": (today - h["last_visit"]).days,
                    }
                )
            elif h["orders"] >= 3:
                vip_count += 1
            elif h["orders"] == 2:
                repeat_count += 1
            else:
                one_time_count += 1

        total_buying_customers = len(history_map)
        repeat_buyers = sum(1 for h in history_map.values() if h["orders"] >= 2)
        repeat_rate_pct = (
            (repeat_buyers / total_buying_customers * 100) if total_buying_customers > 0 else 0.0
        )

        active_customers_count = len(period_cust_map)
        avg_customer_spend = (
            (registered_revenue / active_customers_count) if active_customers_count > 0 else 0.0
        )
        total_revenue = registered_revenue + walkin_revenue
        registered_share_pct = (
            (registered_revenue / total_revenue * 100) if total_revenue > 0 else 0.0
        )

        top_customers = sorted(
            [
                {
                    "id": b["id"],
                    "name": b["name"],
                    "phone": b["phone"],
                    "orders": b["orders"],
                    "total_spend": round(b["total_spend"], 2),
                    "avg_basket": round(b["total_spend"] / b["orders"], 2) if b["orders"] > 0 else 0.0,
                    "total_debt": round(b["total_debt"], 2),
                    "last_visit": b["last_visit"].isoformat(),
                }
                for b in period_cust_map.values()
            ],
            key=lambda x: x["total_spend"],
            reverse=True,
        )[:10]

        at_risk_list.sort(key=lambda x: x["historical_spend"], reverse=True)

        return {
            "summary": {
                "days": days,
                "currency": base_currency,
                "active_customers": active_customers_count,
                "new_customers": new_customers_count,
                "repeat_rate_pct": round(repeat_rate_pct, 1),
                "avg_customer_spend": round(avg_customer_spend, 2),
                "registered_revenue": round(registered_revenue, 2),
                "walkin_revenue": round(walkin_revenue, 2),
                "registered_orders": registered_orders,
                "walkin_orders": walkin_orders,
                "registered_share_pct": round(registered_share_pct, 1),
            },
            "segments": [
                {"segment": "VIP (3+)", "key": "vip", "count": vip_count},
                {"segment": "Repeat (2)", "key": "repeat", "count": repeat_count},
                {"segment": "One-Time", "key": "one_time", "count": one_time_count},
                {"segment": "Dormant (30d+)", "key": "dormant", "count": dormant_count},
            ],
            "acquisition_series": list(daily_acq_map.values()),
            "top_customers": top_customers,
            "at_risk_customers": at_risk_list[:10],
        }

    @staticmethod
    def get_staff_intelligence(tenant, days: int = 30):
        """
        Staff & Cashier performance intelligence:
        - Orders, revenue, collected cash, credit extended, and avg basket per staff user
        """
        days = max(1, min(days, 365))
        base_currency = getattr(tenant, "base_currency", None) or "CDF"
        today = timezone.now().date()
        start_date = today - timedelta(days=days - 1)

        sales_qs = Sale.objects.filter(
            tenant=tenant,
            status__in=ACTIVE_SALE_STATUSES,
            created_at__date__gte=start_date,
        ).select_related("user")

        staff_map: dict[str, dict] = {}
        total_revenue = 0.0
        total_orders = 0

        for sale in sales_qs:
            rev = _to_base(tenant, sale.total_amount, sale.currency)
            paid = _to_base(tenant, sale.paid_amount, sale.currency)
            debt = _to_base(tenant, sale.debt_amount, sale.currency)
            total_revenue += rev
            total_orders += 1

            u = sale.user
            staff_key = str(u.id) if u else "unassigned"
            staff_name = (
                (getattr(u, "username", None) or u.email or "Staff")
                if u
                else "System / Unassigned"
            )
            staff_email = (u.email or "") if u else ""
            staff_role = (getattr(u, "role", "") or "") if u else ""

            bucket = staff_map.setdefault(
                staff_key,
                {
                    "staff_id": staff_key,
                    "name": staff_name,
                    "email": staff_email,
                    "role": staff_role,
                    "orders_count": 0,
                    "revenue": 0.0,
                    "collected": 0.0,
                    "credit_given": 0.0,
                },
            )
            bucket["orders_count"] += 1
            bucket["revenue"] += rev
            bucket["collected"] += paid
            bucket["credit_given"] += debt

        staff_series = sorted(
            [
                {
                    "staff_id": b["staff_id"],
                    "name": b["name"],
                    "email": b["email"],
                    "role": b["role"],
                    "orders_count": b["orders_count"],
                    "revenue": round(b["revenue"], 2),
                    "collected": round(b["collected"], 2),
                    "credit_given": round(b["credit_given"], 2),
                    "avg_basket": round(b["revenue"] / b["orders_count"], 2)
                    if b["orders_count"] > 0
                    else 0.0,
                    "share_pct": round((b["revenue"] / total_revenue * 100), 1)
                    if total_revenue > 0
                    else 0.0,
                }
                for b in staff_map.values()
            ],
            key=lambda x: x["revenue"],
            reverse=True,
        )

        active_staff_count = len(staff_series)
        top_performer = staff_series[0]["name"] if staff_series else "—"
        avg_orders_per_staff = (
            round(total_orders / active_staff_count, 1) if active_staff_count > 0 else 0.0
        )

        return {
            "summary": {
                "days": days,
                "currency": base_currency,
                "active_staff_count": active_staff_count,
                "top_performer": top_performer,
                "total_revenue": round(total_revenue, 2),
                "total_orders": total_orders,
                "avg_orders_per_staff": avg_orders_per_staff,
            },
            "staff_series": staff_series,
        }

    @staticmethod
    def get_home_summary(tenant):
        """
        Real-time Merchant Command Center payload for /dashboard:
        - Today vs. Yesterday pulse (revenue, collected, credit, orders)
        - 7-day revenue & orders chart
        - Latest 6 sales feed
        - Top 5 products over last 7 days
        - Live operational alerts (low/out-of-stock & total customer debt)
        """
        base_currency = getattr(tenant, "base_currency", None) or "CDF"
        today = timezone.now().date()
        yesterday = today - timedelta(days=1)
        seven_days_ago = today - timedelta(days=6)

        recent_two_days = Sale.objects.filter(
            tenant=tenant,
            status__in=ACTIVE_SALE_STATUSES,
            created_at__date__gte=yesterday,
        ).only("total_amount", "paid_amount", "debt_amount", "currency", "created_at")

        today_revenue = 0.0
        yesterday_revenue = 0.0
        today_collected = 0.0
        today_credit = 0.0
        today_orders = 0

        for s in recent_two_days:
            s_date = s.created_at.date()
            rev = _to_base(tenant, s.total_amount, s.currency)
            if s_date == today:
                today_revenue += rev
                today_collected += _to_base(tenant, s.paid_amount, s.currency)
                today_credit += _to_base(tenant, s.debt_amount, s.currency)
                today_orders += 1
            elif s_date == yesterday:
                yesterday_revenue += rev

        if yesterday_revenue > 0:
            revenue_change_pct = ((today_revenue - yesterday_revenue) / yesterday_revenue) * 100.0
        elif today_revenue > 0:
            revenue_change_pct = 100.0
        else:
            revenue_change_pct = 0.0

        chart_7d = DashboardService.get_recent_performance_chart(tenant, days=7)

        latest_sales_qs = (
            Sale.objects.filter(tenant=tenant, status__in=ACTIVE_SALE_STATUSES)
            .select_related("customer", "user")
            .order_by("-created_at")[:6]
        )
        recent_sales = [
            {
                "id": str(s.id),
                "customer_name": s.customer.name if s.customer else "Walk-in",
                "cashier": (
                    (getattr(s.user, "username", None) or s.user.email or "Staff")
                    if s.user
                    else "System"
                ),
                "amount": round(_to_base(tenant, s.total_amount, s.currency), 2),
                "status": s.status,
                "created_at": s.created_at.isoformat(),
            }
            for s in latest_sales_qs
        ]

        # Top 5 products (7D)
        items_7d = SaleItem.objects.filter(
            sale__tenant=tenant,
            sale__status__in=ACTIVE_SALE_STATUSES,
            sale__created_at__date__gte=seven_days_ago,
        ).select_related("sale", "variant", "variant__product")

        prod_map: dict[str, dict] = {}
        for item in items_7d:
            if not item.variant or not item.variant.product:
                continue
            p_name = item.variant.product.name
            rev = _to_base(tenant, item.subtotal, item.sale.currency or base_currency)
            bucket = prod_map.setdefault(
                p_name,
                {"name": p_name, "units_sold": 0.0, "revenue": 0.0},
            )
            bucket["units_sold"] += float(item.quantity or 0)
            bucket["revenue"] += rev

        top_products_7d = sorted(
            [
                {
                    "name": p["name"],
                    "units_sold": round(p["units_sold"], 2),
                    "revenue": round(p["revenue"], 2),
                }
                for p in prod_map.values()
            ],
            key=lambda x: x["revenue"],
            reverse=True,
        )[:5]

        # Operational alerts
        stock_rows = Stock.objects.filter(
            tenant=tenant,
            variant__is_active=True,
            variant__is_deleted=False,
            variant__product__is_deleted=False,
        ).only("quantity", "low_stock_threshold")

        low_stock_count = 0
        out_of_stock_count = 0
        for row in stock_rows:
            qty = float(row.quantity or 0)
            threshold = float(row.low_stock_threshold or 5)
            if qty <= 0:
                out_of_stock_count += 1
            elif qty <= threshold:
                low_stock_count += 1

        debt_agg = Customer.objects.filter(tenant=tenant, total_debt__gt=0).aggregate(
            total=Coalesce(Sum("total_debt"), Value(0, output_field=DecimalField()))
        )
        total_customer_debt = float(debt_agg["total"] or 0)

        return {
            "currency": base_currency,
            "today": {
                "revenue": round(today_revenue, 2),
                "yesterday_revenue": round(yesterday_revenue, 2),
                "revenue_change_pct": round(revenue_change_pct, 1),
                "collected": round(today_collected, 2),
                "credit": round(today_credit, 2),
                "orders": today_orders,
            },
            "chart_7d": chart_7d,
            "recent_sales": recent_sales,
            "top_products_7d": top_products_7d,
            "alerts": {
                "low_stock_count": low_stock_count,
                "out_of_stock_count": out_of_stock_count,
                "total_customer_debt": round(total_customer_debt, 2),
            },
        }

    @staticmethod
    def get_pos_z_report(tenant, target_date=None):
        """
        Daily Z-Report & Cashier Shift Breakdown for a given date (defaults to today),
        reconciling sales and payment channels normalized to tenant.base_currency.
        """
        base_currency = getattr(tenant, "base_currency", None) or "CDF"
        report_date = target_date or timezone.now().date()

        sales_qs = (
            Sale.objects.filter(
                tenant=tenant,
                status__in=ACTIVE_SALE_STATUSES,
                created_at__date=report_date,
            )
            .select_related("user")
            .order_by("created_at")
        )

        payments_qs = Payment.objects.filter(
            tenant=tenant,
            status=Payment.PaymentStatus.SUCCESS,
            sale__created_at__date=report_date,
        ).select_related("sale", "sale__user")

        payments_by_sale: dict = {}
        for p in payments_qs:
            if not p.sale_id:
                continue
            bucket = payments_by_sale.setdefault(
                p.sale_id,
                {"cash": 0.0, "mobile_money": 0.0, "card": 0.0, "other": 0.0},
            )
            amt = _to_base(tenant, p.amount, p.currency)
            method = (p.method or "").upper()
            if method == "CASH":
                bucket["cash"] += amt
            elif method in ("MOBILE_MONEY", "MOMO"):
                bucket["mobile_money"] += amt
            elif method == "CARD":
                bucket["card"] += amt
            else:
                bucket["other"] += amt

        total_sales = 0.0
        cash_collected = 0.0
        mobile_money_collected = 0.0
        card_collected = 0.0
        credit_given = 0.0
        orders_count = 0

        shift_map: dict[str, dict] = {}
        for s in sales_qs:
            rev = _to_base(tenant, s.total_amount, s.currency)
            debt = _to_base(tenant, s.debt_amount, s.currency)
            p_info = payments_by_sale.get(s.id)
            if p_info:
                s_cash = p_info["cash"]
                s_momo = p_info["mobile_money"]
                s_card = p_info["card"] + p_info["other"]
            else:
                # Fallback if paid_amount was recorded directly on Sale
                s_cash = _to_base(tenant, s.paid_amount, s.currency)
                s_momo = 0.0
                s_card = 0.0

            total_sales += rev
            cash_collected += s_cash
            mobile_money_collected += s_momo
            card_collected += s_card
            credit_given += debt
            orders_count += 1

            u = s.user
            staff_key = str(u.id) if u else "unassigned"
            staff_name = (
                (getattr(u, "username", None) or u.email or "Staff")
                if u
                else "System / Unassigned"
            )
            bucket = shift_map.setdefault(
                staff_key,
                {
                    "staff_id": staff_key,
                    "name": staff_name,
                    "first_sale_at": s.created_at,
                    "last_sale_at": s.created_at,
                    "orders_count": 0,
                    "cash_collected": 0.0,
                    "mobile_money_collected": 0.0,
                    "card_collected": 0.0,
                    "credit_given": 0.0,
                    "total_sales": 0.0,
                },
            )
            if s.created_at < bucket["first_sale_at"]:
                bucket["first_sale_at"] = s.created_at
            if s.created_at > bucket["last_sale_at"]:
                bucket["last_sale_at"] = s.created_at
            bucket["orders_count"] += 1
            bucket["cash_collected"] += s_cash
            bucket["mobile_money_collected"] += s_momo
            bucket["card_collected"] += s_card
            bucket["credit_given"] += debt
            bucket["total_sales"] += rev

        cashier_shifts = sorted(
            [
                {
                    "staff_id": b["staff_id"],
                    "name": b["name"],
                    "first_sale_at": b["first_sale_at"].isoformat(),
                    "last_sale_at": b["last_sale_at"].isoformat(),
                    "orders_count": b["orders_count"],
                    "cash_collected": round(b["cash_collected"], 2),
                    "mobile_money_collected": round(b["mobile_money_collected"], 2),
                    "card_collected": round(b["card_collected"], 2),
                    "credit_given": round(b["credit_given"], 2),
                    "total_sales": round(b["total_sales"], 2),
                }
                for b in shift_map.values()
            ],
            key=lambda x: x["total_sales"],
            reverse=True,
        )

        return {
            "date": report_date.isoformat(),
            "currency": base_currency,
            "summary": {
                "total_sales": round(total_sales, 2),
                "orders_count": orders_count,
                "cash_collected": round(cash_collected, 2),
                "mobile_money_collected": round(mobile_money_collected, 2),
                "card_collected": round(card_collected, 2),
                "credit_given": round(credit_given, 2),
                "expected_drawer_cash": round(cash_collected, 2),
            },
            "cashier_shifts": cashier_shifts,
        }
