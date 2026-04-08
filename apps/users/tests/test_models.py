import pytest
from django.core.exceptions import ValidationError
from apps.users.tests.factories import UserFactory
from apps.tenants.tests.factories import TenantFactory
from apps.users.models.user import UserRole
from apps.users.models import User

pytestmark = pytest.mark.django_db

def test_user_requires_tenant_bound():
    """Assert normal platform members fail clean validation explicitly when missing a Tenant context."""
    user = UserFactory.build(tenant=None, is_superuser=False)
    with pytest.raises(ValidationError) as error:
        user.clean()
    assert "tenant" in error.value.message_dict
    assert "required" in str(error.value.message_dict["tenant"])

def test_superuser_bypasses_tenant_lock():
    """Prove superusers ignore basic structural limits bypassing default constraints."""
    admin = UserFactory.build(tenant=None, is_superuser=True)
    admin.clean() # Must safely execute without raising anything

def test_soft_delete_mechanics():
    """Mathematically prove deleting users correctly engages the `SoftDeleteModel` parent flag."""
    user = UserFactory()
    user.soft_delete()
    
    assert user.is_deleted is True
    assert user.deleted_at is not None
    
    # Prove they vanish from objects but wait, soft delete models override manager
    # We test querying logic natively!
    assert User.objects.filter(pk=user.pk).exists() is False
    assert User.all_objects.filter(pk=user.pk).exists() is True

def test_user_str_overrides():
    """Verify clean string presentation."""
    user = UserFactory.build(email="test@domain.com", role=UserRole.OWNER)
    assert str(user) == "test@domain.com (owner)"
