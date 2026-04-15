import factory
import factory.fuzzy
from factory import Faker
from factory import SubFactory
from factory.django import DjangoModelFactory

from apps.products.models import Category
from apps.products.models import Product
from apps.products.models import ProductVariant
from apps.users.tests.factories import TenantFactory


class CategoryFactory(DjangoModelFactory):
    class Meta:
        model = Category
        django_get_or_create = ("slug", "tenant")

    tenant = SubFactory(TenantFactory)
    name = Faker("word")
    slug = Faker("slug")


class ProductFactory(DjangoModelFactory):
    class Meta:
        model = Product
        django_get_or_create = ("slug", "tenant")

    tenant = SubFactory(TenantFactory)
    category = SubFactory(CategoryFactory, tenant=factory.SelfAttribute("..tenant"))
    name = Faker("word")
    slug = Faker("slug")


class ProductVariantFactory(DjangoModelFactory):
    class Meta:
        model = ProductVariant
        django_get_or_create = ("sku",)

    product = SubFactory(ProductFactory)
    sku = Faker("uuid4")
    price = factory.fuzzy.FuzzyDecimal(10.0, 1000.0, precision=2)
    cost_price = factory.fuzzy.FuzzyDecimal(5.0, 500.0, precision=2)
    stock_quantity = factory.fuzzy.FuzzyInteger(0, 100)
