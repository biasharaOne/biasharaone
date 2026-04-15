from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework.test import APIRequestFactory

from apps.users.api.views import UserViewSet

if TYPE_CHECKING:
    from apps.users.models import User


class TestUserViewSet:
    @pytest.fixture
    def api_rf(self) -> APIRequestFactory:
        return APIRequestFactory()

    def test_get_queryset(self, user: User, api_rf: APIRequestFactory):
        view = UserViewSet()
        request = api_rf.get("/fake-url/")
        request.user = user

        view.request = request

        assert user in view.get_queryset()

    def test_me(self, user: User):
        client = APIClient()
        client.force_authenticate(user=user)
        url = reverse("api:users:user-me", kwargs={"version": "v1"})
        response = client.get(url)

        assert response.status_code == 200
        assert response.data["url"] == f"http://testserver/api/v1/users/{user.pk}/"
        assert response.data["name"] == user.name
