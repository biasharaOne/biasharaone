import pytest
from django.core.exceptions import ValidationError

from apps.inventory.models import Stock
from apps.inventory.models import StockMovement
from apps.inventory.models import Warehouse
from apps.inventory.services.stock_service import InventoryService
from apps.products.models import Product
from apps.products.models import ProductVariant
from apps.users.tests.factories import UserFactory


@pytest.fixture
def tenant_user():
    return UserFactory(role="owner")


@pytest.fixture
def warehouse(tenant_user):
    return Warehouse.objects.create(
        tenant=tenant_user.tenant,
        name="Main WH",
        code="WH01",
    )


@pytest.fixture
def variant(tenant_user):
    p = Product.objects.create(tenant=tenant_user.tenant, name="Gadget")
    return ProductVariant.objects.create(product=p, sku="GADGET-01", price=100)


@pytest.mark.django_db
class TestInventoryLogic:
    def test_receive_stock_success(self, tenant_user, warehouse, variant):
        # Initial addition
        stock, movement = InventoryService.update_stock(
            variant=variant,
            warehouse=warehouse,
            quantity_change=50,
            user=tenant_user,
            movement_type=StockMovement.MovementType.RECEIPT,
        )

        assert stock.quantity == 50
        assert StockMovement.objects.count() == 1
        assert movement.type == StockMovement.MovementType.RECEIPT

    def test_prevent_negative_stock(self, tenant_user, warehouse, variant):
        # Create a staff user who doesn't have "inventory.allow_negative" by default
        staff_user = UserFactory(role="staff", tenant=tenant_user.tenant)

        # Add 10 first
        InventoryService.update_stock(variant, warehouse, 10, tenant_user, "RECEIPT")

        # Try to remove 15 using staff user
        with pytest.raises(ValidationError) as exc:
            InventoryService.update_stock(variant, warehouse, -15, staff_user, "SHIPMENT")

        assert "Insufficient stock" in str(exc.value)

    def test_tenant_isolation(self, warehouse, variant):
        # Create another tenant and warehouse
        other_user = UserFactory(role="owner")
        other_wh = Warehouse.objects.create(tenant=other_user.tenant, name="Other WH", code="WH02")

        # Try to update stock in other tenant's warehouse using current variant
        # This should fail because warehouse.tenant != variant.product.tenant
        with pytest.raises(ValidationError) as exc:
            InventoryService.update_stock(variant, other_wh, 10, other_user, "RECEIPT")

        assert "belong to the same tenant" in str(exc.value)

    def test_transfer_stock(self, tenant_user, warehouse, variant):
        wh2 = Warehouse.objects.create(tenant=tenant_user.tenant, name="Secondary", code="WH02")

        # Stock Main with 100
        InventoryService.update_stock(variant, warehouse, 100, tenant_user, "RECEIPT")

        # Transfer 40 to Secondary
        InventoryService.transfer_stock(variant, warehouse, wh2, 40, tenant_user)

        assert Stock.objects.get(warehouse=warehouse, variant=variant).quantity == 60
        assert Stock.objects.get(warehouse=wh2, variant=variant).quantity == 40
        assert StockMovement.objects.count() == 3  # 1 Receipt + 2 Transfer movements (Out/In)

    def test_stock_low_stock_threshold_and_signal(self, tenant_user, warehouse, variant):
        """Verify that Stock creates correctly with low_stock_threshold and signal fires without error."""
        stock = Stock.objects.create(
            tenant=tenant_user.tenant,
            warehouse=warehouse,
            variant=variant,
            quantity=3,
            low_stock_threshold=5,
        )
        assert stock.low_stock_threshold == 5
        assert stock.quantity == 3
