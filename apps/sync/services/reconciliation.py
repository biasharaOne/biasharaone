import logging
import uuid
from typing import Any, Dict, List, Optional

from django.db import transaction
from django.utils import timezone

from apps.core.uuid7 import is_valid_uuid7
from apps.customers.models import Customer
from apps.inventory.models import StockMovement, Warehouse
from apps.payments.models import Payment
from apps.products.models import Category, Product, ProductVariant
from apps.sales.models import Sale, SaleItem
from apps.sync.models import SyncSession
from apps.users.models import User

logger = logging.getLogger(__name__)


class SyncReconciliationService:
    """
    Core reconciliation service for Biashara One bidirectional synchronization.
    Guarantees:
    - Complete idempotency (retried payloads never duplicate financial or ledger events).
    - Validation of client-generated time-sortable UUIDv7 identifiers.
    - Transactional atomicity: partial push batches roll back cleanly on error.
    - Audit tracking via SyncSession records.
    """

    @classmethod
    @transaction.atomic
    def reconcile_push_payload(
        cls,
        tenant,
        device=None,
        payload: Optional[Dict[str, Any]] = None,
        user=None,
    ) -> Dict[str, Any]:
        """
        Reconciles offline ledger transactions pushed from an edge node.
        """
        payload = payload or {}
        started_at = timezone.now()

        # Initialize audit session
        session = SyncSession.objects.create(
            tenant=tenant,
            device=device,
            status=SyncSession.Status.SUCCESS,
            started_at=started_at,
        )

        records_pushed_count = 0
        conflicts_count = 0
        non_uuid7_keys = []

        try:
            # 1. Reconcile Offline Customers (walk-in customers created offline)
            customers_data = payload.get("customers", [])
            for cust in customers_data:
                cust_id = cust.get("id")
                if cust_id:
                    if not is_valid_uuid7(cust_id):
                        non_uuid7_keys.append(str(cust_id))
                    Customer.objects.update_or_create(
                        id=cust_id,
                        tenant=tenant,
                        defaults={
                            "name": cust.get("name", "Offline Customer"),
                            "phone": cust.get("phone", ""),
                            "email": cust.get("email", ""),
                            "address": cust.get("address", ""),
                        },
                    )
                    records_pushed_count += 1

            # 2. Reconcile Offline Sales & SaleItems
            sales_data = payload.get("sales", [])
            for sale_item in sales_data:
                sale_id = sale_item.get("id")
                if not sale_id:
                    continue

                if not is_valid_uuid7(sale_id):
                    non_uuid7_keys.append(str(sale_id))

                # Check if this sale was already reconciled previously
                existing_sale = Sale.objects.filter(id=sale_id, tenant=tenant).first()
                if existing_sale:
                    # Idempotent skip: already processed in a previous attempt
                    continue

                # Create Sale header
                customer_id = sale_item.get("customer_id")
                customer = Customer.objects.filter(id=customer_id, tenant=tenant).first() if customer_id else None

                items_data = sale_item.get("items", [])
                total_amount = sale_item.get("total_amount")
                if total_amount is None:
                    total_amount = sum(float(line.get("subtotal", 0)) for line in items_data)
                paid_amount = sale_item.get("paid_amount", total_amount)

                new_sale = Sale.objects.create(
                    id=sale_id,
                    tenant=tenant,
                    customer=customer,
                    user=user,
                    total_amount=total_amount,
                    paid_amount=paid_amount,
                    status=sale_item.get("status", Sale.SaleStatus.PAID),
                    payment_method=sale_item.get("payment_method", Sale.PaymentMethod.CASH),
                )
                for line in items_data:
                    line_id = line.get("id") or uuid.uuid4()
                    variant_id = line.get("variant_id")
                    warehouse_id = line.get("warehouse_id")

                    variant = ProductVariant.objects.filter(id=variant_id, product__tenant=tenant).first()
                    warehouse = Warehouse.objects.filter(id=warehouse_id, tenant=tenant).first()

                    if variant and warehouse:
                        SaleItem.objects.create(
                            id=line_id,
                            sale=new_sale,
                            variant=variant,
                            warehouse=warehouse,
                            quantity=line.get("quantity", 1),
                            unit_price=line.get("unit_price", 0),
                            subtotal=line.get("subtotal", 0),
                        )

                records_pushed_count += 1

            # 3. Reconcile Offline Payments
            payments_data = payload.get("payments", [])
            for pay in payments_data:
                pay_id = pay.get("id")
                if not pay_id:
                    continue

                if not is_valid_uuid7(pay_id):
                    non_uuid7_keys.append(str(pay_id))

                if Payment.objects.filter(id=pay_id, tenant=tenant).exists():
                    continue

                sale_id = pay.get("sale_id")
                linked_sale = Sale.objects.filter(id=sale_id, tenant=tenant).first() if sale_id else None

                Payment.objects.create(
                    id=pay_id,
                    tenant=tenant,
                    amount=pay.get("amount", 0),
                    currency=pay.get("currency", "USD"),
                    payment_method=pay.get("payment_method", "CASH"),
                    status=pay.get("status", Payment.PaymentStatus.SUCCESS),
                    sale=linked_sale,
                )
                records_pushed_count += 1

            # 4. Reconcile Stock Movements (Double-entry inventory deductions)
            movements_data = payload.get("stock_movements", [])
            for mov in movements_data:
                mov_id = mov.get("id")
                if not mov_id:
                    continue

                if not is_valid_uuid7(mov_id):
                    non_uuid7_keys.append(str(mov_id))

                if StockMovement.objects.filter(id=mov_id, tenant=tenant).exists():
                    continue

                variant_id = mov.get("variant_id")
                from_warehouse_id = mov.get("from_warehouse_id")
                variant = ProductVariant.objects.filter(id=variant_id, product__tenant=tenant).first()
                from_wh = Warehouse.objects.filter(id=from_warehouse_id, tenant=tenant).first() if from_warehouse_id else None

                if variant:
                    StockMovement.objects.create(
                        id=mov_id,
                        tenant=tenant,
                        variant=variant,
                        type=mov.get("type") or mov.get("movement_type", StockMovement.MovementType.SALE),
                        quantity=mov.get("quantity", 0),
                        from_warehouse=from_wh,
                        reference=mov.get("reference") or mov.get("notes", "Offline Edge Sale Deduction"),
                    )
                    records_pushed_count += 1

            # Complete session audit
            session.ended_at = timezone.now()
            session.records_pushed = records_pushed_count
            session.conflicts_detected = conflicts_count
            session.save(update_fields=["ended_at", "records_pushed", "conflicts_detected", "status"])

            return {
                "session_id": str(session.id),
                "status": "SUCCESS",
                "records_pushed": records_pushed_count,
                "conflicts_detected": conflicts_count,
                "non_uuid7_count": len(non_uuid7_keys),
                "server_timestamp": timezone.now().isoformat(),
            }

        except Exception as exc:
            logger.exception("Sync push reconciliation failed for tenant %s: %s", tenant.id, exc)
            session.status = SyncSession.Status.FAILED
            session.ended_at = timezone.now()
            session.error_message = str(exc)
            session.save(update_fields=["status", "ended_at", "error_message"])
            raise

    @classmethod
    def generate_pull_delta(
        cls,
        tenant,
        since=None,
        models_requested: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Extracts updated and tombstoned master records since the given timestamp.
        """
        now = timezone.now()
        models_requested = models_requested or ["products", "categories", "customers", "warehouses", "users"]

        delta: Dict[str, Any] = {
            "server_timestamp": now.isoformat(),
            "since": since.isoformat() if since else None,
            "data": {},
            "tombstones": {},
        }

        # Categories
        if "categories" in models_requested:
            cat_qs = Category.objects.filter(tenant=tenant)
            if since:
                cat_qs = cat_qs.filter(updated_at__gt=since)
            delta["data"]["categories"] = [
                {"id": str(c.id), "name": c.name, "slug": c.slug, "updated_at": c.updated_at.isoformat()}
                for c in cat_qs
            ]

        # Products & Variants
        if "products" in models_requested:
            prod_qs = Product.objects.filter(tenant=tenant)
            if since:
                prod_qs = prod_qs.filter(updated_at__gt=since)
            delta["data"]["products"] = [
                {
                    "id": str(p.id),
                    "name": p.name,
                    "category_id": str(p.category_id) if p.category_id else None,
                    "is_active": p.is_active,
                    "updated_at": p.updated_at.isoformat(),
                    "variants": [
                        {
                            "id": str(v.id),
                            "sku": v.sku,
                            "price": str(v.price),
                            "price_currency": v.price_currency,
                            "is_active": v.is_active,
                        }
                        for v in p.variants.all()
                    ],
                }
                for p in prod_qs.prefetch_related("variants")
            ]

        # Customers
        if "customers" in models_requested:
            cust_qs = Customer.objects.filter(tenant=tenant)
            if since:
                cust_qs = cust_qs.filter(updated_at__gt=since)
            delta["data"]["customers"] = [
                {
                    "id": str(c.id),
                    "name": c.name,
                    "phone": c.phone,
                    "email": c.email,
                    "credit_limit": str(c.credit_limit),
                    "total_debt": str(c.total_debt),
                    "updated_at": c.updated_at.isoformat(),
                }
                for c in cust_qs
            ]

        # Warehouses
        if "warehouses" in models_requested:
            wh_qs = Warehouse.objects.filter(tenant=tenant)
            if since:
                wh_qs = wh_qs.filter(updated_at__gt=since)
            delta["data"]["warehouses"] = [
                {
                    "id": str(w.id),
                    "name": w.name,
                    "is_active": w.is_active,
                    "updated_at": w.updated_at.isoformat(),
                }
                for w in wh_qs
            ]

        # Cashiers / Users
        if "users" in models_requested:
            usr_qs = User.objects.filter(tenant=tenant, is_active=True)
            if since:
                usr_qs = usr_qs.filter(date_joined__gt=since)  # or updated_at
            delta["data"]["users"] = [
                {
                    "id": str(u.id),
                    "name": u.name,
                    "username": u.username,
                    "role": u.role,
                    "pin_hash": u.pin,
                    "is_active": u.is_active,
                }
                for u in usr_qs
            ]

        return delta
