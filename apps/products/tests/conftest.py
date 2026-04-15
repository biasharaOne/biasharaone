import pytest

from apps.users.tests.factories import TenantFactory
from apps.users.tests.factories import UserFactory


@pytest.fixture
def tenant_a():
    return TenantFactory(name="Tenant A")


@pytest.fixture
def tenant_b():
    return TenantFactory(name="Tenant B")


@pytest.fixture
def owner_a(tenant_a):
    return UserFactory(role="owner", tenant=tenant_a)


@pytest.fixture
def owner_b(tenant_b):
    return UserFactory(role="owner", tenant=tenant_b)


@pytest.fixture
def category(owner_a):
    from apps.products.models import Category

    return Category.objects.create(
        tenant=owner_a.tenant,
        name="Electronics",
        slug="electronics",
    )
