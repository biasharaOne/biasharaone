import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.products.models import Category
from apps.products.models import Product
from apps.products.models import ProductVariant
from apps.users.tests.factories import UserFactory


@pytest.fixture
def product_owner():
    return UserFactory(role="owner")


@pytest.fixture
def category(product_owner):
    return Category.objects.create(
        tenant=product_owner.tenant,
        name="Electronics",
        slug="electronics",
    )


@pytest.mark.django_db
class TestProductAPI:
    def setup_method(self):
        self.client = APIClient()

    def test_list_products_tenant_isolation(self, product_owner, category):
        # Create product for Tenant A
        Product.objects.create(
            tenant=product_owner.tenant,
            category=category,
            name="Tenant A Product",
        )

        # Create another tenant and product
        other_user = UserFactory(role="owner")
        Product.objects.create(
            tenant=other_user.tenant,
            name="Tenant B Product",
        )

        # Authenticate as Tenant A
        self.client.force_authenticate(user=product_owner)
        url = reverse("api:product-list", kwargs={"version": "v1"})

        response = self.client.get(url)

        assert response.status_code == status.HTTP_200_OK
        # Should only see Tenant A's products
        results = response.data["results"] if "results" in response.data else response.data
        assert len(results) == 1
        assert results[0]["name"] == "Tenant A Product"

    def test_create_product_with_variants(self, product_owner, category):
        self.client.force_authenticate(user=product_owner)
        url = reverse("api:product-list", kwargs={"version": "v1"})

        data = {
            "name": "Smartphone X",
            "category": category.id,
            "description": "High-end smartphone",
            "is_active": True,
        }

        response = self.client.post(url, data)

        assert response.status_code == status.HTTP_201_CREATED
        assert Product.objects.filter(name="Smartphone X", tenant=product_owner.tenant).exists()

    def test_staff_can_view_but_not_manage(self, product_owner, category):
        from apps.users.tests.factories import UserFactory

        staff_user = UserFactory(role="staff", tenant=product_owner.tenant)

        self.client.force_authenticate(user=staff_user)
        url = reverse("api:product-list", kwargs={"version": "v1"})

        # GET is allowed for staff
        get_response = self.client.get(url)
        assert get_response.status_code == status.HTTP_200_OK

        # POST is denied for staff (requires products.manage)
        post_response = self.client.post(url, {"name": "Unauthorized Pro"})
        assert post_response.status_code == status.HTTP_403_FORBIDDEN

    def test_list_variants_tenant_isolation(self, product_owner, category):
        # Create product and variant for Tenant A
        p1 = Product.objects.create(tenant=product_owner.tenant, name="P1")
        ProductVariant.objects.create(product=p1, sku="SKU1", price=10)

        # Create another tenant and product/variant
        other_user = UserFactory(role="owner")
        p2 = Product.objects.create(tenant=other_user.tenant, name="P2")
        ProductVariant.objects.create(product=p2, sku="SKU2", price=20)

        self.client.force_authenticate(user=product_owner)
        url = reverse("api:variant-list", kwargs={"version": "v1"})

        response = self.client.get(url)

        assert response.status_code == status.HTTP_200_OK
        # Should only see Tenant A's variants
        results = response.data["results"] if "results" in response.data else response.data
        assert len(results) == 1
        assert results[0]["sku"] == "SKU1"
