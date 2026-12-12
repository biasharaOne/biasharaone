import uuid
from decimal import Decimal

from django.db import transaction
from django.utils.translation import gettext as _

from apps.inventory.models.allocation import Allocation
from apps.inventory.models.stock import Stock


class AllocationService:
    """
    Handles row-level locking and allocation of stock.
    """

    @staticmethod
    @transaction.atomic
    def allocate_stock(
        variant_id: str | uuid.UUID,
        warehouse_id: str | uuid.UUID,
        quantity: Decimal,
        sale_id: str | uuid.UUID | None = None,
    ) -> Allocation:
        """
        Locks the Stock row, checks availability, and creates an Allocation.
        Raises ValueError if stock is insufficient.
        """
        # Lock the row using select_for_update
        stock = Stock.objects.select_for_update().get(
            variant_id=variant_id,  # type: ignore[misc]
            warehouse_id=warehouse_id,
        )

        available_quantity = stock.quantity - stock.allocated_quantity

        if available_quantity < quantity:
            raise ValueError(_(f"Insufficient stock for variant {stock.variant.sku}. Available: {available_quantity}"))

        stock.allocated_quantity += quantity
        stock.save(update_fields=["allocated_quantity"])

        return Allocation.objects.create(
            stock=stock,
            quantity_allocated=quantity,
            sale_id=sale_id,
        )

    @staticmethod
    @transaction.atomic
    def deallocate_stock(allocation_id: str | uuid.UUID):
        """
        Releases an allocation and restores the available quantity.
        """
        allocation = Allocation.objects.select_related("stock").get(id=allocation_id)

        # Lock the stock row
        stock = Stock.objects.select_for_update().get(id=allocation.stock.id)

        stock.allocated_quantity -= allocation.quantity_allocated
        # Ensure allocated_quantity doesn't drop below 0
        stock.allocated_quantity = max(stock.allocated_quantity, 0)  # type: ignore[assignment]

        stock.save(update_fields=["allocated_quantity"])

        allocation.delete()

    @staticmethod
    @transaction.atomic
    def fulfill_allocation(allocation_id: str | uuid.UUID):
        """
        Converts an allocation into an actual stock reduction (when order is fulfilled).
        """
        allocation = Allocation.objects.select_related("stock").get(id=allocation_id)

        # Lock the stock row
        stock = Stock.objects.select_for_update().get(id=allocation.stock.id)

        stock.allocated_quantity -= allocation.quantity_allocated
        stock.quantity -= allocation.quantity_allocated

        # Guard rails
        stock.allocated_quantity = max(stock.allocated_quantity, 0)  # type: ignore[assignment]
        stock.quantity = max(stock.quantity, 0)  # type: ignore[assignment]

        stock.save(update_fields=["allocated_quantity", "quantity"])

        # Optional: generate a StockMovement record here to log the actual reduction

        allocation.delete()
