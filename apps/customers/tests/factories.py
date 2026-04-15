import factory
import factory.fuzzy
from factory import Faker
from factory import SubFactory
from factory.django import DjangoModelFactory

from apps.customers.models.customer import Customer
from apps.customers.models.debt import DebtRecord
from apps.tenants.tests.factories import TenantFactory


class CustomerFactory(DjangoModelFactory):
    class Meta:
        model = Customer
        django_get_or_create = ("phone", "tenant")

    tenant = SubFactory(TenantFactory)
    name = Faker("name")
    phone = factory.Sequence(lambda n: f"24381{n:07d}")
    is_active = True
    total_debt = factory.fuzzy.FuzzyDecimal(0, 5000, precision=2)


class DebtRecordFactory(DjangoModelFactory):
    class Meta:
        model = DebtRecord

    tenant = SubFactory(TenantFactory)
    customer = SubFactory(CustomerFactory, tenant=factory.SelfAttribute("..tenant"))
    amount = factory.fuzzy.FuzzyDecimal(10, 1000, precision=2)
    type = "CREDIT_SALE"
