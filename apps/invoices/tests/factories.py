import factory
from django.contrib.contenttypes.models import ContentType
from factory import Faker
from factory import SubFactory
from factory.django import DjangoModelFactory

from apps.invoices.models import Invoice
from apps.invoices.models import InvoiceNumberSequence
from apps.tenants.tests.factories import TenantFactory


class InvoiceNumberSequenceFactory(DjangoModelFactory):
    class Meta:
        model = InvoiceNumberSequence

    tenant = SubFactory(TenantFactory)
    last_value = 0


class InvoiceFactory(DjangoModelFactory):
    class Meta:
        model = Invoice

    tenant = SubFactory(TenantFactory)

    # Generic Foreign Key setup
    source_object = SubFactory("apps.sales.tests.factories.SaleFactory", tenant=factory.SelfAttribute("..tenant"))
    source_content_type = factory.LazyAttribute(
        lambda o: ContentType.objects.get_for_model(o.source_object),
    )
    source_object_id = factory.SelfAttribute("source_object.id")

    number = factory.Sequence(lambda n: f"TEST-2026-{n:05d}")
    sequence = factory.Sequence(lambda n: n)
    file_url = Faker("url")
    file_hash = factory.Faker("sha256")
    signature = factory.Faker("sha256")
    language = "en"
    document_type = Invoice.DocumentType.PDF

    # Generic Foreign Key handling would usually require manual setup in tests,
    # but we can provide defaults if needed.
