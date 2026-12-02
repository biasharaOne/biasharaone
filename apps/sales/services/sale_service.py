from dataclasses import dataclass
from dataclasses import field
from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext_lazy as _

from apps.customers.services.customer_service import CustomerService
from apps.finance.models import DebtRecord
from apps.inventory.models import StockMovement
from apps.inventory.services.stock_service import InventoryService
from apps.payments.models import Payment
from apps.payments.services.currency_service import CurrencyService
from apps.sales.models import Sale
from apps.sales.models import SaleItem


@dataclass
class SaleContext:
    """
    Encapsulates all inputs required to process a sale transaction.
    Replaces the 10-argument process_sale() signature with a typed, extensible object.
    """

    tenant: Any
    user: Any
    items_data: list
    customer: Any = None
    paid_amount: Decimal = Decimal("0")
    payment_method: str = "CASH"
    currency: str = "USD"
    paid_amount_currency: str | None = None
    reference: str = ""
    metadata: dict = field(default_factory=dict)


class SaleService:
    """
    Master orchestrator for sell transactions.
    Ensures atomic consistency between Sales, Inventory, and Customer Debt.
    """

    @staticmethod
    @transaction.atomic
    def process_sale(ctx: SaleContext) -> Sale:
        """
        Executes a complete checkout flow from a SaleContext.
        - Deducts stock per item.
        - Calculates total.
        - Records debt if paid_amount < total.
        - Returns finalized Sale object.
        """
        # Resolve optional fields with defaults
        if ctx.paid_amount_currency is None:
            ctx.paid_amount_currency = ctx.currency
        if ctx.metadata is None:
            ctx.metadata = {}

        total_amount = Decimal("0")
        sale_items_to_create = []

        # 1. First Pass: Calculate Total and Prepare Items
        for item in ctx.items_data:
            variant = item["variant"]
            warehouse = item["warehouse"]
            quantity = Decimal(str(item["quantity"]))
            unit_price = Decimal(str(item["unit_price"]))

            subtotal = quantity * unit_price
            total_amount += subtotal

            sale_items_to_create.append(
                {
                    "variant": variant,
                    "warehouse": warehouse,
                    "quantity": quantity,
                    "unit_price": unit_price,
                    "subtotal": subtotal,
                },
            )

        # 2. Financial & Currency Logic
        paid_amount = Decimal(str(ctx.paid_amount))
        rate = CurrencyService.get_exchange_rate(ctx.tenant, ctx.paid_amount_currency, ctx.currency)

        # Normalize paid_amount to Sale Currency for debt calculation
        paid_amount_in_sale_currency = CurrencyService.convert_amount(
            amount=paid_amount,
            from_currency=ctx.paid_amount_currency,
            to_currency=ctx.currency,
            rate=rate,
        )

        debt_amount = total_amount - paid_amount_in_sale_currency

        if debt_amount > 0:
            if not ctx.customer:
                raise ValidationError(
                    _("A customer must be specified for credit sales (partial or full debt)."),
                )
            if paid_amount == 0:
                ctx.payment_method = Sale.PaymentMethod.DEBT
            elif ctx.payment_method != Sale.PaymentMethod.MIXED:
                ctx.payment_method = Sale.PaymentMethod.MIXED

        if debt_amount <= 0:
            sale_status = Sale.SaleStatus.PAID
        elif paid_amount_in_sale_currency > 0:
            sale_status = Sale.SaleStatus.PARTIALLY_PAID
        else:
            sale_status = Sale.SaleStatus.PENDING_PAYMENT

        # 3. Create Sale Header
        sale = Sale.objects.create(
            tenant=ctx.tenant,
            customer=ctx.customer,
            user=ctx.user,
            total_amount=total_amount,
            paid_amount=paid_amount_in_sale_currency,  # Normalized
            debt_amount=debt_amount,
            currency=ctx.currency,
            effective_exchange_rate=rate,
            payment_method=ctx.payment_method,
            status=sale_status,
            reference=ctx.reference,
            metadata=ctx.metadata,
        )

        # 4. Record Payment in centralized ledger (if any money was actually paid)
        if paid_amount > 0:
            Payment.objects.create(
                tenant=ctx.tenant,
                sale=sale,
                customer=ctx.customer,
                user=ctx.user,
                amount=paid_amount_in_sale_currency,  # Normalized amount
                currency=ctx.currency,  # Sale currency
                original_amount=paid_amount,  # What the customer actually gave
                original_currency=ctx.paid_amount_currency,
                exchange_rate=rate,
                payment_method=ctx.payment_method,
                status=Payment.PaymentStatus.SUCCESS,
                reference=ctx.reference,
            )

        # 5. Deduct Stock & Create SaleItems
        for item_data in sale_items_to_create:
            InventoryService.update_stock(
                variant=item_data["variant"],
                warehouse=item_data["warehouse"],
                quantity_change=-item_data["quantity"],
                user=ctx.user,
                movement_type=StockMovement.MovementType.SALE,
                unit_cost=item_data["variant"].cost_price,
                currency=item_data["variant"].cost_price_currency,
                reference=f"SALE-{sale.id}",
                metadata={"sale_id": str(sale.id)},
            )

            SaleItem.objects.create(
                sale=sale,
                variant=item_data["variant"],
                warehouse=item_data["warehouse"],
                quantity=item_data["quantity"],
                unit_price=item_data["unit_price"],
                subtotal=item_data["subtotal"],
            )

        # 6. Record Debt via CustomerService (if applicable)
        if debt_amount > 0:
            CustomerService.adjust_debt(
                customer_id=ctx.customer.id,
                amount=debt_amount,
                record_type=DebtRecord.RecordType.CREDIT_SALE,
                user=ctx.user,
                reference=f"SALE-{sale.id}",
                metadata={"sale_id": str(sale.id)},
            )

        # 7. Trigger Notifications
        from apps.notifications.services import NotificationHub

        NotificationHub.trigger(
            event_name="sale_completed",
            user=ctx.user,
            tenant=ctx.tenant,
            context={
                "sale_id": str(sale.id),
                "total_amount": str(sale.total_amount),
                "currency": sale.currency,
                "customer_name": ctx.customer.name if ctx.customer else str(_("Walk-in Customer")),
            },
        )

        return sale
