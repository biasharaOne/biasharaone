from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.inventory.models import Stock
from apps.inventory.models import StockMovement


class InventoryService:
    """
    High-integrity service for managing stock operations with
    concurrency locking and strict audit logging.
    """

    @staticmethod
    @transaction.atomic
    def update_stock(
        variant,
        warehouse,
        quantity_change,
        user,
        movement_type,
        reference="",
        metadata=None,
        unit_cost=None,
        currency=None,
    ):
        """
        Increments or decrements stock for a specific variant in a warehouse.
        Locks the row during transaction to handle high-concurrency environments.
        """
        if metadata is None:
            metadata = {}

        if warehouse.tenant_id != variant.product.tenant_id:
            raise ValidationError(_("Warehouse and Product Variant must belong to the same tenant."))

        # 1. Lock retrieval using select_for_update() to prevent race conditions.
        stock, _created = Stock.objects.select_for_update().get_or_create(
            tenant=variant.product.tenant,
            warehouse=warehouse,
            variant=variant,
            defaults={"quantity": Decimal("0")},
        )

        # Convert to Decimal safely
        change = Decimal(str(quantity_change))
        new_quantity = stock.quantity + change

        # 2. Prevent Negative Inventory
        # We allow an override via a custom capability if needed in the future
        if new_quantity < 0:
            # Check for override capability on user
            if not user.has_capability("inventory.allow_negative"):
                raise ValidationError(
                    _("Insufficient stock for SKU %(sku)s in warehouse %(wh)s. available: %(qty)s, requested: %(req)s")
                    % {
                        "sku": variant.sku,
                        "wh": warehouse.code,
                        "qty": stock.quantity,
                        "req": abs(quantity_change),
                    },
                )

        # 3. Update the snapshot
        stock.quantity = new_quantity
        if movement_type in (StockMovement.MovementType.RECEIPT, StockMovement.MovementType.ADJUSTMENT):
            stock.last_counted_at = timezone.now()
        stock.save()

        # 4. Create the Movement Audit Ledger (The immutable record)
        from_wh = warehouse if quantity_change < 0 else None
        to_wh = warehouse if quantity_change > 0 else None
        resolved_unit_cost = unit_cost if unit_cost is not None else variant.cost_price
        resolved_currency = (
            currency
            or (variant.cost_price_currency if unit_cost is None and variant.cost_price is not None else None)
            or getattr(variant.product.tenant, "base_currency", "CDF")
            or "CDF"
        )

        movement = StockMovement.objects.create(
            tenant=variant.product.tenant,
            variant=variant,
            from_warehouse=from_wh,
            to_warehouse=to_wh,
            quantity=abs(quantity_change),
            unit_cost=resolved_unit_cost,
            currency=resolved_currency,
            type=movement_type,
            user=user,
            reference=reference,
            metadata=metadata,
        )

        return stock, movement

    @staticmethod
    @transaction.atomic
    def transfer_stock(variant, from_warehouse, to_warehouse, quantity, user, reference=""):
        """
        Moves stock between two physical warehouses atomically.
        """
        if quantity <= 0:
            raise ValidationError(_("Transfer quantity must be positive."))

        # Deduct from source
        InventoryService.update_stock(
            variant=variant,
            warehouse=from_warehouse,
            quantity_change=-quantity,
            user=user,
            movement_type=StockMovement.MovementType.TRANSFER,
            reference=reference,
            metadata={"direction": "OUT", "partner_wh": to_warehouse.code},
        )

        # Add to destination
        InventoryService.update_stock(
            variant=variant,
            warehouse=to_warehouse,
            quantity_change=quantity,
            user=user,
            movement_type=StockMovement.MovementType.TRANSFER,
            reference=reference,
            metadata={"direction": "IN", "partner_wh": from_warehouse.code},
        )

        return True
