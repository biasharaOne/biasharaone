import factory
import factory.fuzzy
from factory import SubFactory
from factory.django import DjangoModelFactory

from apps.inventory.tests.factories import WarehouseFactory
from apps.products.tests.factories import ProductVariantFactory
from apps.sales.models import Sale
from apps.sales.models import SaleItem
from apps.tenants.tests.factories import TenantFactory


class SaleFactory(DjangoModelFactory):
    class Meta:
        model = Sale

    tenant = SubFactory(TenantFactory)
    total_amount = factory.fuzzy.FuzzyDecimal(0, 10000, precision=2)
    paid_amount = factory.fuzzy.FuzzyDecimal(0, 10000, precision=2)
    debt_amount = factory.LazyAttribute(lambda o: o.total_amount - o.paid_amount)
    status = Sale.SaleStatus.PAID


class SaleItemFactory(DjangoModelFactory):
    class Meta:
        model = SaleItem

    sale = SubFactory(SaleFactory)
    variant = SubFactory(ProductVariantFactory, product__tenant=factory.SelfAttribute("..sale.tenant"))
    warehouse = SubFactory(WarehouseFactory, tenant=factory.SelfAttribute("..sale.tenant"))
    quantity = factory.fuzzy.FuzzyInteger(1, 10)
    unit_price = factory.SelfAttribute("variant.price")
    subtotal = factory.LazyAttribute(lambda o: o.quantity * o.unit_price)
