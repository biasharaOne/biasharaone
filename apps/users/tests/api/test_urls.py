from __future__ import annotations

from typing import TYPE_CHECKING

from django.urls import resolve
from django.urls import reverse

if TYPE_CHECKING:
    from apps.users.models import User


def test_user_detail(user: User):
    assert (
        reverse("api:users:user-detail", kwargs={"pk": user.pk, "version": "v1"})
        == f"/api/v1/users/{user.pk}/"
    )
    assert (
        resolve(f"/api/v1/users/{user.pk}/").view_name == "api:users:user-detail"
    )


def test_user_list():
    assert (
        reverse("api:users:user-list", kwargs={"version": "v1"}) == "/api/v1/users/"
    )
    assert resolve("/api/v1/users/").view_name == "api:users:user-list"


def test_user_me():
    assert (
        reverse("api:users:user-me", kwargs={"version": "v1"}) == "/api/v1/users/me/"
    )
    assert resolve("/api/v1/users/me/").view_name == "api:users:user-me"
