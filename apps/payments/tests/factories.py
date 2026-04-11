import factory
from factory import SubFactory, Faker
from factory.django import DjangoModelFactory
from apps.payments.models.payment import Payment
from apps.tenants.tests.factories import TenantFactory

class PaymentFactory(DjangoModelFactory):
    class Meta:
        model = Payment

    tenant = SubFactory(TenantFactory)
    amount = factory.fuzzy.FuzzyDecimal(10, 5000, precision=2)
    currency = "USD"
    status = "SUCCESS"
    payment_method = factory.Iterator(["CASH", "M-PESA", "BANK"])
