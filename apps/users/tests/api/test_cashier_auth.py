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
        from django.core.cache import cache
        cache.clear()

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

    def test_user_has_pin_property_and_serializer_field(self):
        """Verify that has_pin property and UserSerializer field accurately reflect PIN state."""
        self.assertTrue(self.cashier.has_pin)
        self.assertFalse(self.owner.has_pin)

        me_url = reverse("api:users:user-me", kwargs={"version": "v1"})

        # Check cashier /me response
        self.client.force_authenticate(user=self.cashier)
        cashier_res = self.client.get(me_url)
        self.assertEqual(cashier_res.status_code, status.HTTP_200_OK)
        self.assertTrue(cashier_res.data["has_pin"])

        # Check owner /me response
        self.client.force_authenticate(user=self.owner)
        owner_res = self.client.get(me_url)
        self.assertEqual(owner_res.status_code, status.HTTP_200_OK)
        self.assertFalse(owner_res.data["has_pin"])

    def test_manager_can_set_and_modify_own_pin(self):
        """Store manager/owner can set and modify their own PIN without passing user_id."""
        self.client.force_authenticate(user=self.owner)

        # 1. Set own PIN
        payload = {
            "pin": "7788",
            "pin_confirm": "7788",
        }
        response = self.client.post(self.set_pin_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.owner.refresh_from_db()
        self.assertTrue(self.owner.has_pin)
        self.assertTrue(self.owner.check_pin("7788"))

        # 2. Modify own PIN to a new value
        modify_payload = {
            "pin": "9900",
            "pin_confirm": "9900",
        }
        modify_response = self.client.post(self.set_pin_url, modify_payload, format="json")
        self.assertEqual(modify_response.status_code, status.HTTP_200_OK)

        self.owner.refresh_from_db()
        self.assertTrue(self.owner.check_pin("9900"))
        self.assertFalse(self.owner.check_pin("7788"))

    def test_staff_creation_is_password_only_without_pin(self):
        """Staff creation requires username and password, with no PIN required or assigned initially."""
        from apps.users.api.serializers.staff import StaffCreateSerializer

        # Test request context with owner
        from rest_framework.test import APIRequestFactory
        factory = APIRequestFactory()
        request = factory.post("/api/v1/users/staff/")
        request.user = self.owner

        data = {
            "name": "New Cashier Bob",
            "username": "cashier_bob_pw",
            "password": "Password12345!",
            "role": "staff_cashier",
        }
        serializer = StaffCreateSerializer(data=data, context={"request": request})
        self.assertTrue(serializer.is_valid(), serializer.errors)
        created_user = serializer.save()

        self.assertEqual(created_user.username, "cashier_bob_pw")
        self.assertTrue(created_user.check_password("Password12345!"))
        # PIN is NOT set initially
        self.assertFalse(created_user.has_pin)
        self.assertIsNone(created_user.pin)

    def test_cashier_without_pin_can_login_with_password(self):
        """A newly created cashier who has no PIN can log in directly using their password."""
        # Cashier Bob has no PIN
        bob = User.objects.create_user(
            username="cashier_bob_no_pin",
            password="SecurePassword123!",
            role=UserRole.STAFF_CASHIER,
            tenant=self.tenant,
        )
        self.assertFalse(bob.has_pin)

        payload = {
            "identifier": "cashier_bob_no_pin",
            "password": "SecurePassword123!",
        }
        response = self.client.post(self.login_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertEqual(response.data["user"]["username"], "cashier_bob_no_pin")
        self.assertFalse(response.data["user"]["has_pin"])

    def test_cashier_login_with_root_alias_url(self):
        """POS edge root alias /api/v1/auth/cashier-login/ resolves and authenticates correctly."""
        root_url = reverse("api:cashier-login-root", kwargs={"version": "v1"})
        payload = {
            "identifier": "cashier_alice",
            "pin": "1234",
        }
        response = self.client.post(root_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
