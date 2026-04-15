from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext_lazy as _

from apps.customers.models import DebtRecord
from apps.customers.services.customer_service import CustomerService
from apps.inventory.models import StockMovement
from apps.inventory.services.stock_service import InventoryService
from apps.payments.models import Payment
from apps.payments.services.currency_service import CurrencyService
from apps.sales.models import Sale
from apps.sales.models import SaleItem


class SaleService:
    """
    Master orchestrator for sell transactions.
    Ensures atomic consistency between Sales, Inventory, and Customer Debt.
    """

    @staticmethod
    @transaction.atomic
    def process_sale(  # noqa: C901, PLR0913
        tenant,
        user,
        items_data,
        customer=None,
        paid_amount=0,
        payment_method="CASH",
        currency="USD",
        paid_amount_currency=None,
        reference="",
        metadata=None,
    ):
        """
        Executes a complete checkout flow.
        - Deducts stock per item.
        - Calculates total.
        - Records debt if paid_amount < total.
        - Returns finalized Sale object.
        """
        if metadata is None:
            metadata = {}

        total_amount = Decimal("0")
        sale_items_to_create = []

        # 1. First Pass: Calculate Total and Prepare Items
        # (We do inventory deduction per item in the next step inside the same transaction)
        for item in items_data:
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
        paid_amount = Decimal(str(paid_amount))
        if paid_amount_currency is None:
            paid_amount_currency = currency

        rate = CurrencyService.get_tenant_rate(tenant)

        # Normalize paid_amount to Sale Currency for debt calculation
        paid_amount_in_sale_currency = CurrencyService.convert_amount(
            amount=paid_amount,
            from_currency=paid_amount_currency,
            to_currency=currency,
            rate=rate,
        )

        debt_amount = total_amount - paid_amount_in_sale_currency

        if debt_amount > 0:
            if not customer:
                raise ValidationError(_("A customer must be specified for credit sales (partial or full debt)."))
            if paid_amount == 0:
                payment_method = Sale.PaymentMethod.DEBT
            elif payment_method != Sale.PaymentMethod.MIXED:
                payment_method = Sale.PaymentMethod.MIXED

        # 3. Create Sale Header
        sale = Sale.objects.create(
            tenant=tenant,
            customer=customer,
            user=user,
            total_amount=total_amount,
            paid_amount=paid_amount_in_sale_currency,  # Normalized
            debt_amount=debt_amount,
            currency=currency,
            effective_exchange_rate=rate,
            payment_method=payment_method,
            reference=reference,
            metadata=metadata,
        )

        # 4. Record Payment in centralized ledger (if any money was actually paid)
        if paid_amount > 0:
            Payment.objects.create(
                tenant=tenant,
                sale=sale,
                customer=customer,
                user=user,
                amount=paid_amount_in_sale_currency,  # Normalized amount
                currency=currency,  # Sale currency
                original_amount=paid_amount,  # What the customer actually gave
                original_currency=paid_amount_currency,
                exchange_rate=rate,
                payment_method=payment_method,
                status=Payment.PaymentStatus.SUCCESS,
                reference=reference,
            )

        # 5. Deduct Stock & Create SaleItems
        for item_data in sale_items_to_create:
            InventoryService.update_stock(
                variant=item_data["variant"],
                warehouse=item_data["warehouse"],
                quantity_change=-item_data["quantity"],
                user=user,
                movement_type=StockMovement.MovementType.SALE,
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
                customer_id=customer.id,
                amount=debt_amount,
                record_type=DebtRecord.RecordType.CREDIT_SALE,
                user=user,
                reference=f"SALE-{sale.id}",
                metadata={"sale_id": str(sale.id)},
            )

        # 7. Trigger Notifications
        from apps.notifications.services import NotificationHub

        NotificationHub.trigger(
            event_name="sale_completed",
            user=user,
            tenant=tenant,
            context={
                "sale_id": str(sale.id),
                "total_amount": str(sale.total_amount),
                "currency": sale.currency,
                "customer_name": customer.name if customer else str(_("Walk-in Customer")),
            },
        )

        return sale
