import uuid
from datetime import timedelta
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.core.uuid7 import extract_uuid7_datetime, is_valid_uuid7, uuid7
from apps.customers.models import Customer
from apps.devices.models import RegisteredDevice
from apps.inventory.models import StockMovement, Warehouse
from apps.payments.models import Payment
from apps.products.models import Category, Product, ProductVariant
from apps.sales.models import Sale
from apps.sync.models import SyncSession
from apps.tenants.models import Tenant
from apps.users.models import User
from apps.users.models.choices import UserRole


class SyncProtocolTests(APITestCase):
    """
    Test suite for Phase 3: Bidirectional Ledger Sync Protocol & UUIDv7 Validation.
    """

    def setUp(self):
        # 1. Setup Tenant and Owner
        self.tenant = Tenant.objects.create(
            name="Apex Retail Edge",
            subdomain="apexretail",
        )
        self.user = User.objects.create_user(
            username="apex_cashier",
            email="cashier@apexretail.local",
            password="Password123!",
            tenant=self.tenant,
            role=UserRole.STAFF_CASHIER,
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(user=self.user)

        # 2. Setup Registered Device
        self.device = RegisteredDevice.objects.create(
            tenant=self.tenant,
            name="POS Terminal Pi 4 #01",
            device_type=RegisteredDevice.DeviceType.LOCAL_SERVER,
            mac_address="b8:27:eb:11:22:33",
        )

        # 3. Setup Warehouse & Products
        self.warehouse = Warehouse.objects.create(
            tenant=self.tenant,
            name="Main Kigali Store",
            is_active=True,
        )
        self.category = Category.objects.create(
            tenant=self.tenant,
            name="Beverages",
            slug="beverages",
        )
        self.product = Product.objects.create(
            tenant=self.tenant,
            name="Mineral Water 500ml",
            category=self.category,
            is_active=True,
        )
        self.variant = ProductVariant.objects.create(
            product=self.product,
            sku="WAT-500ML",
            price=500.00,
            is_active=True,
        )

        # 4. URLs
        self.push_url = reverse("api:sync:sync-push", kwargs={"version": "v1"})
        self.pull_url = reverse("api:sync:sync-pull", kwargs={"version": "v1"})
        self.status_url = reverse("api:sync:sync-status", kwargs={"version": "v1"})

    def test_uuid7_generation_and_validation(self):
        """Verify that uuid7 generates compliant RFC 9562 version 7 identifiers."""
        u7 = uuid7()
        self.assertEqual(u7.version, 7)
        self.assertTrue(is_valid_uuid7(u7))
        self.assertTrue(is_valid_uuid7(str(u7)))

        # Standard UUIDv4 should not be detected as UUIDv7
        u4 = uuid.uuid4()
        self.assertFalse(is_valid_uuid7(u4))
        self.assertFalse(is_valid_uuid7("not-a-uuid"))

        # Timestamp extraction should reflect current time
        extracted_time = extract_uuid7_datetime(u7)
        self.assertIsNotNone(extracted_time)
        delta_seconds = abs((timezone.now() - extracted_time).total_seconds())
        self.assertLess(delta_seconds, 5.0)

    def test_sync_push_creates_offline_records_idempotently(self):
        """Edge appliance pushes offline sales, payments, and movements with UUIDv7 keys."""
        sale_uuid = uuid7()
        payment_uuid = uuid7()
        movement_uuid = uuid7()
        customer_uuid = uuid7()

        payload = {
            "device_id": str(self.device.id),
            "customers": [
                {
                    "id": str(customer_uuid),
                    "name": "Walk-in Offline Customer",
                    "phone": "+250788111222",
                }
            ],
            "sales": [
                {
                    "id": str(sale_uuid),
                    "customer_id": str(customer_uuid),
                    "status": "PAID",
                    "payment_method": "CASH",
                    "items": [
                        {
                            "id": str(uuid7()),
                            "variant_id": str(self.variant.id),
                            "warehouse_id": str(self.warehouse.id),
                            "quantity": 2,
                            "unit_price": "500.00",
                            "subtotal": "1000.00",
                        }
                    ],
                }
            ],
            "payments": [
                {
                    "id": str(payment_uuid),
                    "sale_id": str(sale_uuid),
                    "amount": "1000.00",
                    "currency": "USD",
                    "payment_method": "CASH",
                    "status": "SUCCESS",
                }
            ],
            "stock_movements": [
                {
                    "id": str(movement_uuid),
                    "variant_id": str(self.variant.id),
                    "from_warehouse_id": str(self.warehouse.id),
                    "movement_type": "SALE",
                    "quantity": 2,
                    "notes": "Offline sale deduction",
                }
            ],
        }

        # First Push: All records should be created
        response = self.client.post(self.push_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "SUCCESS")
        self.assertEqual(response.data["records_pushed"], 4)

        # Verify records exist in database with exact UUIDs
        self.assertTrue(Sale.objects.filter(id=sale_uuid, tenant=self.tenant).exists())
        self.assertTrue(Payment.objects.filter(id=payment_uuid, tenant=self.tenant).exists())
        self.assertTrue(StockMovement.objects.filter(id=movement_uuid, tenant=self.tenant).exists())
        self.assertTrue(Customer.objects.filter(id=customer_uuid, tenant=self.tenant).exists())

        # Verify SyncSession log was recorded
        self.assertTrue(
            SyncSession.objects.filter(tenant=self.tenant, status=SyncSession.Status.SUCCESS).exists()
        )

        # Second Push (Idempotency Test): Re-sending the identical payload must not duplicate records
        retry_response = self.client.post(self.push_url, payload, format="json")
        self.assertEqual(retry_response.status_code, status.HTTP_200_OK)
        # Should detect existing sales and not recreate
        self.assertEqual(Sale.objects.filter(tenant=self.tenant).count(), 1)
        self.assertEqual(Payment.objects.filter(tenant=self.tenant).count(), 1)
        self.assertEqual(StockMovement.objects.filter(tenant=self.tenant).count(), 1)

    def test_sync_pull_delta_master_data(self):
        """Edge appliance pulls master catalog data changed since a timestamp."""
        # 1. Full bootstrap pull (no since parameter)
        response = self.client.get(self.pull_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("data", response.data)
        products = response.data["data"].get("products", [])
        self.assertTrue(any(p["id"] == str(self.product.id) for p in products))

        # 2. Delta pull with future timestamp (nothing changed yet)
        future_time = timezone.now() + timedelta(hours=1)
        future_response = self.client.get(
            f"{self.pull_url}?since={future_time.isoformat()}"
        )
        self.assertEqual(future_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(future_response.data["data"].get("products", [])), 0)

    def test_sync_status_endpoint(self):
        """Verifies the health check and status reporting endpoint."""
        response = self.client.get(self.status_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["tenant_id"], str(self.tenant.id))
        self.assertIn("server_time", response.data)
