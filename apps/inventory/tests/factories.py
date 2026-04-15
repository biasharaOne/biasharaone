import factory
from factory import Faker
from factory import SubFactory
from factory.django import DjangoModelFactory

from apps.inventory.models.warehouse import Warehouse
from apps.tenants.tests.factories import TenantFactory


class WarehouseFactory(DjangoModelFactory):
    class Meta:
        model = Warehouse
        django_get_or_create = ("code", "tenant")

    tenant = SubFactory(TenantFactory)
    name = Faker("city")
    code = factory.Sequence(lambda n: f"WH-{n:03d}")
    is_active = True
