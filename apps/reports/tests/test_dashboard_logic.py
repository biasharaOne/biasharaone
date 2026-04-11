import pytest
from apps.reports.services.dashboard_service import DashboardService
from apps.tenants.tests.factories import TenantFactory
from apps.sales.tests.factories import SaleFactory, SaleItemFactory
from apps.customers.tests.factories import CustomerFactory, DebtRecordFactory
from apps.payments.tests.factories import PaymentFactory
from apps.products.tests.factories import ProductVariantFactory, CategoryFactory

@pytest.mark.django_db
class TestDashboardLogic:

    def test_summary_metrics_accuracy(self):
        tenant = TenantFactory(base_currency="USD")
        
        # 1. Setup Sales
        SaleFactory(tenant=tenant, total_amount=100, status="COMPLETED")
        SaleFactory(tenant=tenant, total_amount=50, status="COMPLETED") # Total 150
        SaleFactory(tenant=tenant, total_amount=200, status="CANCELLED") # Should be ignored
        
        # 2. Setup Debt
        CustomerFactory(tenant=tenant, total_debt=500)
        
        # 3. Setup Payments
        PaymentFactory(tenant=tenant, amount=300, status="PENDING")
        PaymentFactory(tenant=tenant, amount=100, status="SUCCESS") # Should be ignored for 'pending_payments'
        
        metrics = DashboardService.get_summary_metrics(tenant)
        
        assert metrics["sales"]["last_30_days"] == 150.0
        assert metrics["financials"]["total_debt"] == 500.0
        assert metrics["financials"]["pending_payments"] == 300.0

    def test_inventory_analytics_valuation(self):
        tenant = TenantFactory(base_currency="USD")
        cat = CategoryFactory(tenant=tenant, name="Tech")
        
        # 1. Setup stock
        # Variant 1: 10 items * $5 cost = $50
        v1 = ProductVariantFactory(
            product__tenant=tenant, 
            product__category=cat,
            stock_quantity=10, 
            cost_price=5,
            low_stock_threshold=2
        )
        # Variant 2: 5 items * $20 cost = $100
        v2 = ProductVariantFactory(
            product__tenant=tenant, 
            product__category=cat,
            stock_quantity=5, 
            cost_price=20,
            low_stock_threshold=10 # Low stock! (5 <= 10)
        )
        
        analytics = DashboardService.get_inventory_analytics(tenant)
        
        assert analytics["valuation"]["total"] == 150.0 # 50 + 100
        assert analytics["health"]["low_stock"] == 1
        assert analytics["health"]["total_variants"] == 2

    def test_financial_intelligence_profit(self):
        tenant = TenantFactory()
        
        # Setup a Sale with Items
        sale = SaleFactory(tenant=tenant, status="COMPLETED")
        
        # Item 1: Qty 2, Unit Price $50 (Subtotal 100), Cost $30. Profit = 40.
        variant1 = ProductVariantFactory(product__tenant=tenant, cost_price=30)
        SaleItemFactory(sale=sale, variant=variant1, quantity=2, unit_price=50, subtotal=100)
        
        # Item 2: Qty 1, Unit Price $20 (Subtotal 20), Cost $15. Profit = 5.
        variant2 = ProductVariantFactory(product__tenant=tenant, cost_price=15)
        SaleItemFactory(sale=sale, variant=variant2, quantity=1, unit_price=20, subtotal=20)
        
        # Total Revenue: 120. Total Cost: 2*30 + 1*15 = 75. Profit = 45. Margin = 45/120 = 37.5%
        
        intel = DashboardService.get_financial_intelligence(tenant)
        
        assert intel["profitability"]["revenue"] == 120.0
        assert intel["profitability"]["gross_profit"] == 45.0
        assert intel["profitability"]["margin_percentage"] == 37.5
