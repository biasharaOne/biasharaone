from django.core.exceptions import ValidationError
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.tenants.models import Tenant
from apps.users.models import User
from apps.users.models.choices import UserRole


class CashierAuthenticationTests(APITestCase):
    """
    Test suite for Phase 2: Local Edge Cashier PIN & JWT Authentication.
    """

    def setUp(self):
        # Create a test tenant
        self.tenant = Tenant.objects.create(
            name="Alpha Retail Edge",
            subdomain="alpharetail",
        )

        # Create Tenant Owner
        self.owner = User.objects.create_user(
            username="store_owner",
            email="owner@alpharetail.local",
            password="SecurePassword123!",
            tenant=self.tenant,
            role=UserRole.TENANT_OWNER,
            is_active=True,
            is_verified=True,
        )

        # Create Cashier
        self.cashier = User.objects.create_user(
            username="cashier_alice",
            email="alice@alpharetail.local",
            phone_number="+250780000001",
            password="TemporaryPassword123!",
            tenant=self.tenant,
            role=UserRole.STAFF_CASHIER,
            is_active=True,
            is_verified=True,
        )
        self.cashier.set_pin("1234")
        self.cashier.save()

        # URLs
        self.login_url = reverse("api:users:cashier-login", kwargs={"version": "v1"})
        self.set_pin_url = reverse("api:users:set-cashier-pin", kwargs={"version": "v1"})

    def test_user_model_pin_hashing_and_verification(self):
        """Verify that PINs are securely hashed and validated via check_pin."""
        user = User.objects.create_user(
            username="test_pin_user",
            password="Password123!",
            tenant=self.tenant,
            role=UserRole.STAFF_CASHIER,
        )
        # Setting a valid 4-digit PIN
        user.set_pin("9876")
        user.save()

        # Raw PIN must NOT equal stored hash
        self.assertNotEqual(user.pin, "9876")
        self.assertTrue(user.check_pin("9876"))
        self.assertFalse(user.check_pin("1111"))

        # Invalid formats must raise ValidationError
        with self.assertRaises(ValidationError):
            user.set_pin("12")  # Too short

        with self.assertRaises(ValidationError):
            user.set_pin("1234567")  # Too long

        with self.assertRaises(ValidationError):
            user.set_pin("abcd")  # Non-numeric

    def test_cashier_login_success_with_username(self):
        """Cashier successfully logs in using username and 4-digit PIN."""
        payload = {
            "identifier": "cashier_alice",
            "pin": "1234",
        }
        response = self.client.post(self.login_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["user"]["username"], "cashier_alice")
        self.assertEqual(response.data["user"]["role"], "STAFF_CASHIER")

    def test_cashier_login_success_with_phone_number(self):
        """Cashier successfully logs in using phone number as identifier."""
        payload = {
            "identifier": "+250780000001",
            "pin": "1234",
        }
        response = self.client.post(self.login_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertEqual(response.data["user"]["id"], str(self.cashier.id))

    def test_cashier_login_invalid_pin_rejected(self):
        """Wrong PIN is rejected with HTTP 400."""
        payload = {
            "identifier": "cashier_alice",
            "pin": "9999",
        }
        response = self.client.post(self.login_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotIn("access", response.data)

    def test_cashier_login_user_without_pin_rejected(self):
        """User with no PIN configured cannot authenticate via PIN endpoint."""
        cashier_no_pin = User.objects.create_user(
            username="cashier_bob",
            password="Password123!",
            tenant=self.tenant,
            role=UserRole.STAFF_CASHIER,
        )
        payload = {
            "identifier": "cashier_bob",
            "pin": "1234",
        }
        response = self.client.post(self.login_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("No PIN is configured", str(response.data))

    def test_owner_can_set_cashier_pin(self):
        """Store owner can set/reset a cashier's PIN."""
        self.client.force_authenticate(user=self.owner)

        payload = {
            "user_id": str(self.cashier.id),
            "pin": "5555",
            "pin_confirm": "5555",
        }
        response = self.client.post(self.set_pin_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify that cashier can now log in with the new PIN
        self.client.logout()
        login_response = self.client.post(
            self.login_url,
            {"identifier": "cashier_alice", "pin": "5555"},
            format="json",
        )
        self.assertEqual(login_response.status_code, status.HTTP_200_OK)

    def test_set_pin_mismatch_rejected(self):
        """Mismatched PIN confirmation is rejected."""
        self.client.force_authenticate(user=self.owner)

        payload = {
            "user_id": str(self.cashier.id),
            "pin": "1234",
            "pin_confirm": "9999",
        }
        response = self.client.post(self.set_pin_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("pin_confirm", str(response.data))
