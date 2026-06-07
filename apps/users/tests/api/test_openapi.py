from http import HTTPStatus

import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from apps.users.tests.factories import UserFactory


@pytest.mark.django_db
def test_api_docs_accessible_by_admin():
    client = APIClient()
    superuser = UserFactory(is_superuser=True, is_staff=True)
    client.force_authenticate(user=superuser)
    url = reverse("api-docs")
    response = client.get(url)
    assert response.status_code == HTTPStatus.OK


@pytest.mark.django_db
def test_api_docs_not_accessible_by_anonymous_users():
    client = APIClient()
    url = reverse("api-docs")
    response = client.get(url)
    assert response.status_code == HTTPStatus.UNAUTHORIZED


@pytest.mark.django_db
def test_api_schema_generated_successfully():
    client = APIClient()
    superuser = UserFactory(is_superuser=True, is_staff=True)
    client.force_authenticate(user=superuser)
    url = reverse("api-schema")
    response = client.get(url)
    assert response.status_code == HTTPStatus.OK
