from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext_lazy as _

from apps.customers.models import Customer
from apps.customers.models import DebtRecord


class CustomerService:
    """
    Service layer for customer-related financial operations.
    Ensures absolute consistency between Customer snapshot and Debt Ledger.
    """

    @staticmethod
    @transaction.atomic
    def adjust_debt(customer_id, amount, record_type, user, reference="", metadata=None):  # noqa: PLR0913
        """
        Increments (borrow) or decrements (pay) a customer's debt.
        Uses select_for_update to handle high-concurrency balance updates.
        """
        if metadata is None:
            metadata = {}

        # 1. Row-level lock on the customer record
        customer = Customer.objects.select_for_update().get(id=customer_id)

        # 2. Calculate new balance
        change = Decimal(str(amount))
        new_debt = customer.total_debt + change

        # 3. Optional: Validation against credit limit (only for borrowing)
        if change > 0 and customer.credit_limit > 0:
            if new_debt > customer.credit_limit:
                # We could raise an error or just log it.
                # For now, we allow it but it's good to have the logic place.
                pass

        # 4. Update snapshot
        customer.total_debt = new_debt
        customer.save()

        # 5. Create immutable DebtRecord
        record = DebtRecord.objects.create(
            tenant=customer.tenant,
            customer=customer,
            amount=change,
            type=record_type,
            user=user,
            reference=reference,
            metadata=metadata,
        )

        return customer, record

    @staticmethod
    @transaction.atomic
    def record_payment(customer_id, amount, user, method="CASH", reference=""):
        """
        Specialized helper for recording a debt payment.
        """
        if amount <= 0:
            raise ValidationError(_("Payment amount must be positive."))

        return CustomerService.adjust_debt(
            customer_id=customer_id,
            amount=-amount,  # Reduction in debt
            record_type=DebtRecord.RecordType.PAYMENT,
            user=user,
            reference=reference,
            metadata={"payment_method": method},
        )
