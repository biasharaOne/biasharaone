import csv
import io

from django.db.models import DecimalField
from django.db.models import Sum
from django.db.models import Value
from django.db.models.functions import Coalesce

from apps.finance.models import DebtRecord
from apps.products.models import ProductVariant
from apps.sales.models import Sale


class ExportService:
    """
    Service for generating downloadable reports in CSV format.
    """

    @staticmethod
    def generate_inventory_csv(tenant):
        """
        Exports the current inventory state with valuation.
        """
        output = io.StringIO()
        writer = csv.writer(output)

        # Header
        writer.writerow(
            ["SKU", "Product Name", "Category", "Stock Quantity", "Cost Price", "Total Valuation", "Currency"],
        )

        variants = (
            ProductVariant.objects.filter(product__tenant=tenant, is_active=True)
            .select_related("product", "product__category")
            .annotate(total_stock=Coalesce(Sum("stocks__quantity"), Value(0, output_field=DecimalField())))
        )

        for v in variants:
            total_stock = float(getattr(v, "total_stock", 0))
            cost_price = float(v.cost_price or 0)
            valuation = round(total_stock * cost_price, 2)
            writer.writerow(
                [
                    v.sku,
                    v.product.name,
                    v.product.category.name if v.product.category else "Uncategorized",
                    total_stock,
                    cost_price,
                    valuation,
                    v.cost_price_currency,
                ],
            )

        return output.getvalue()

    @staticmethod
    def generate_debt_report_csv(tenant):
        """
        Exports outstanding debt and aging data.
        """
        output = io.StringIO()
        writer = csv.writer(output)

        # Header
        writer.writerow(["Customer Name", "Customer Email", "Debt Amount", "Created At", "Currency"])

        debt_records = DebtRecord.objects.filter(tenant=tenant).select_related("customer")

        for record in debt_records:
            writer.writerow(
                [
                    record.customer.name,
                    record.customer.email,
                    float(record.amount),
                    record.created_at.strftime("%Y-%m-%d %H:%M"),
                    tenant.base_currency,
                ],
            )

        return output.getvalue()

    @staticmethod
    def generate_sales_log_csv(tenant):
        """
        Exports all completed sales for the current tenant.
        """
        output = io.StringIO()
        writer = csv.writer(output)

        # Header
        writer.writerow(["Order ID", "Customer", "Date", "Payment Method", "Total Amount", "Status", "Currency"])

        sales = Sale.objects.filter(
            tenant=tenant,
            status__in=[Sale.SaleStatus.PAID, Sale.SaleStatus.FULFILLED],
        ).select_related("customer")

        for sale in sales:
            writer.writerow(
                [
                    sale.id,
                    sale.customer.name if sale.customer else "Guest",
                    sale.created_at.strftime("%Y-%m-%d %H:%M"),
                    sale.payment_method,
                    float(sale.total_amount),
                    sale.status,
                    sale.currency,
                ],
            )

        return output.getvalue()
