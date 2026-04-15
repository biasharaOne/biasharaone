import csv
import io

from apps.customers.models import DebtRecord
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

        variants = ProductVariant.objects.filter(product__tenant=tenant, is_active=True).select_related(
            "product",
            "product__category",
        )

        for v in variants:
            valuation = float(v.stock_quantity * (v.cost_price or 0))
            writer.writerow(
                [
                    v.sku,
                    v.product.name,
                    v.product.category.name if v.product.category else "Uncategorized",
                    v.stock_quantity,
                    float(v.cost_price or 0),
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

        sales = Sale.objects.filter(tenant=tenant, status="COMPLETED").select_related("customer")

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
