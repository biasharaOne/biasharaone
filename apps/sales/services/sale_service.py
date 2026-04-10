from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from decimal import Decimal

from apps.sales.models import Sale, SaleItem
from apps.inventory.services.stock_service import InventoryService
from apps.inventory.models import StockMovement
from apps.customers.services.customer_service import CustomerService
from apps.customers.models import DebtRecord

class SaleService:
    """
    Master orchestrator for sell transactions.
    Ensures atomic consistency between Sales, Inventory, and Customer Debt.
    """

    @staticmethod
    @transaction.atomic
    def process_sale(tenant, user, items_data, customer=None, paid_amount=0, payment_method="CASH", reference="", metadata=None):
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
            
            sale_items_to_create.append({
                "variant": variant,
                "warehouse": warehouse,
                "quantity": quantity,
                "unit_price": unit_price,
                "subtotal": subtotal
            })

        # 2. Debt Logic Enforcment
        paid_amount = Decimal(str(paid_amount))
        debt_amount = total_amount - paid_amount
        
        if debt_amount > 0:
            if not customer:
                raise ValidationError(_("A customer must be specified for credit sales (partial or full debt)."))
            
            # Simple check if payment_method should be upgraded to MIXED or DEBT
            if paid_amount == 0:
                payment_method = Sale.PaymentMethod.DEBT
            elif payment_method != Sale.PaymentMethod.MIXED:
                # If they didn't specify mixed but there's debt, we force it
                payment_method = Sale.PaymentMethod.MIXED

        # 3. Create Sale Header
        sale = Sale.objects.create(
            tenant=tenant,
            customer=customer,
            user=user,
            total_amount=total_amount,
            paid_amount=paid_amount,
            debt_amount=debt_amount,
            payment_method=payment_method,
            reference=reference,
            metadata=metadata
        )

        # 4. Deduct Stock & Create SaleItems
        for item_data in sale_items_to_create:
            # Deduct stock using InventoryService (which handles row-locking and validation)
            InventoryService.update_stock(
                variant=item_data["variant"],
                warehouse=item_data["warehouse"],
                quantity_change=-item_data["quantity"],
                user=user,
                movement_type=StockMovement.MovementType.SALE,
                reference=f"SALE-{sale.id}",
                metadata={"sale_id": str(sale.id)}
            )

            # Create the SaleItem
            SaleItem.objects.create(
                sale=sale,
                variant=item_data["variant"],
                warehouse=item_data["warehouse"],
                quantity=item_data["quantity"],
                unit_price=item_data["unit_price"],
                subtotal=item_data["subtotal"]
            )

        # 5. Record Debt via CustomerService (if applicable)
        if debt_amount > 0:
            CustomerService.adjust_debt(
                customer_id=customer.id,
                amount=debt_amount,
                record_type=DebtRecord.RecordType.CREDIT_SALE,
                user=user,
                reference=f"SALE-{sale.id}",
                metadata={"sale_id": str(sale.id)}
            )

        return sale
