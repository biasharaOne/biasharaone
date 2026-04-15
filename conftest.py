from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from apps.users.tests.factories import UserFactory

if TYPE_CHECKING:
    from apps.users.models import User


@pytest.fixture(autouse=True)
def _media_storage(settings, tmpdir) -> None:
    settings.MEDIA_ROOT = tmpdir.strpath


@pytest.fixture(autouse=True)
def _clear_audit_context() -> None:
    """Ensure audit context is clean before and after every test."""
    from apps.core.context import clear_audit_context

    clear_audit_context()
    yield
    clear_audit_context()


@pytest.fixture
def user(db) -> User:
    return UserFactory.create()


@pytest.fixture
def bootstrap_billing_plans(db):
    from apps.billing.models import SubscriptionPlan

    free_plan, _ = SubscriptionPlan.objects.update_or_create(
        slug="free",
        defaults={
            "name": "Free Plan",
            "max_products": 50,
            "max_staff": 2,
            "allow_images": False,
            "restricted_capabilities": ["reports.financials.view", "reports.export.view"],
        },
    )
    pro_plan, _ = SubscriptionPlan.objects.update_or_create(
        slug="pro",
        defaults={
            "name": "Pro Plan",
            "max_products": 0,
            "max_staff": 10,
            "allow_images": True,
            "restricted_capabilities": [],
        },
    )
    return free_plan, pro_plan
