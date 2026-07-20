import pytest

from apps.users.models.user import UserRole
from apps.users.tests.factories import UserFactory


@pytest.mark.django_db
class TestCapabilitySystem:
    def test_owner_has_universal_capability(self):
        owner = UserFactory(role=UserRole.TENANT_OWNER)
        assert owner.has_capability("any.action") is True
        assert owner.has_capability("god.mode") is True

    def test_staff_capabilities(self):
        staff = UserFactory(role=UserRole.STAFF_CASHIER)
        assert staff.has_capability("sales.create") is True
        assert staff.has_capability("products.view") is True
        assert staff.has_capability("users.manage") is False

    def test_superuser_bypass(self):
        admin = UserFactory(is_superuser=True, role=UserRole.CUSTOMER)
        assert admin.has_capability("any.secret") is True


@pytest.mark.django_db
class TestRoleSignals:
    def test_owner_is_not_staff(self):
        owner = UserFactory(role=UserRole.TENANT_OWNER)
        # Verify signal forces is_staff to False for security
        assert owner.is_staff is False

    def test_admin_is_not_staff(self):
        admin = UserFactory(role=UserRole.ADMIN)
        assert admin.is_staff is False

    def test_customer_is_not_staff(self):
        customer = UserFactory(role=UserRole.CUSTOMER)
        assert customer.is_staff is False
