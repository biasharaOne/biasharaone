from factory import Faker
from factory.django import DjangoModelFactory

from apps.tenants.models.tenant import Tenant


class TenantFactory(DjangoModelFactory[Tenant]):
    name = Faker("company")
    subdomain = Faker("slug")

    class Meta:
        model = Tenant
        django_get_or_create = ["subdomain"]
