import pytest
from django.core.exceptions import ValidationError

from apps.customers.models import Customer
from apps.inventory.models import Stock
from apps.inventory.models import Warehouse
from apps.products.models import Category
from apps.products.models import Product
from apps.products.models import ProductVariant
from apps.sales.models import Sale
from apps.sales.services.sale_service import SaleContext
from apps.sales.services.sale_service import SaleService
from apps.users.tests.factories import UserFactory


@pytest.mark.django_db
class TestSaleCheckout:
    def setup_data(self):
        """Helper to create minimal environment."""
        self.user = UserFactory()
        self.tenant = self.user.tenant

        self.category = Category.objects.create(tenant=self.tenant, name="Electronics")
        self.product = Product.objects.create(
            tenant=self.tenant,
            category=self.category,
            name="Phone",
        )
        self.variant = ProductVariant.objects.create(
            product=self.product,
            sku="PH-001",
            price=1000.00,
        )
        self.warehouse = Warehouse.objects.create(
            tenant=self.tenant,
            name="Main WH",
            code="MWH",
        )
        self.customer = Customer.objects.create(
            tenant=self.tenant,
            name="Test Client",
            phone="+250000000001",
        )

    def test_full_cash_sale_success(self):
        self.setup_data()
        # Setup initial stock
        Stock.objects.create(tenant=self.tenant, warehouse=self.warehouse, variant=self.variant, quantity=100)

        items_data = [
            {
                "variant": self.variant,
                "warehouse": self.warehouse,
                "quantity": 5,
                "unit_price": 1000.00,
            },
        ]

        sale = SaleService.process_sale(
            SaleContext(
                tenant=self.tenant,
                user=self.user,
                items_data=items_data,
                paid_amount=5000.00,
                payment_method="CASH",
            ),
        )

        assert sale.total_amount == 5000.00
        assert sale.paid_amount == 5000.00
        assert sale.items.count() == 1

        # Verify stock deduction
        stock = Stock.objects.get(warehouse=self.warehouse, variant=self.variant)
        assert stock.quantity == 95

    def test_partial_debt_sale_success(self):
        self.setup_data()
        Stock.objects.create(tenant=self.tenant, warehouse=self.warehouse, variant=self.variant, quantity=100)

        items_data = [
            {
                "variant": self.variant,
                "warehouse": self.warehouse,
                "quantity": 10,
                "unit_price": 1000.00,
            },
        ]

        # 10000 total, 4000 paid, 6000 debt
        sale = SaleService.process_sale(
            SaleContext(
                tenant=self.tenant,
                user=self.user,
                items_data=items_data,
                customer=self.customer,
                paid_amount=4000.00,
                payment_method="MIXED",
            ),
        )

        assert sale.total_amount == 10000.00
        assert sale.debt_amount == 6000.00

        # Verify Customer debt snapshot
        self.customer.refresh_from_db()
        assert self.customer.total_debt == 6000.00

    def test_debt_sale_requires_customer(self):
        self.setup_data()
        items_data = [
            {
                "variant": self.variant,
                "warehouse": self.warehouse,
                "quantity": 1,
                "unit_price": 1000.00,
            },
        ]

        with pytest.raises(ValidationError, match="A customer must be specified"):
            SaleService.process_sale(
                SaleContext(
                    tenant=self.tenant,
                    user=self.user,
                    items_data=items_data,
                    paid_amount=0,
                    customer=None,
                ),
            )

    def test_sale_rollback_on_stock_failure(self):
        self.setup_data()
        # Setup initial stock for only 5 units
        Stock.objects.create(tenant=self.tenant, warehouse=self.warehouse, variant=self.variant, quantity=5)
        # Change user to cashier so they don't bypass negative stock checks
        self.user.role = "staff_cashier"
        self.user.save()

        items_data = [
            {
                "variant": self.variant,
                "warehouse": self.warehouse,
                "quantity": 10,  # Requesting 10 will fail
                "unit_price": 1000.00,
            },
        ]

        with pytest.raises(ValidationError, match="Insufficient stock"):
            SaleService.process_sale(
                SaleContext(
                    tenant=self.tenant,
                    user=self.user,
                    items_data=items_data,
                    customer=self.customer,
                    paid_amount=0,
                ),
            )

        # Verify NO Sale was created
        assert Sale.objects.count() == 0
        # Verify NO Debt was charged
        self.customer.refresh_from_db()
        assert self.customer.total_debt == 0
