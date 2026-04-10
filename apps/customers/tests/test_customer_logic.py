import pytest
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from apps.customers.models import Customer, DebtRecord
from apps.customers.services.customer_service import CustomerService
from apps.users.tests.factories import UserFactory

@pytest.mark.django_db
class TestCustomerLogic:
    def test_customer_creation(self):
        """Verify basic customer creation with mandatory phone."""
        user = UserFactory()
        customer = Customer.objects.create(
            tenant=user.tenant,
            name="John Doe",
            phone="+250788123456"
        )
        assert customer.name == "John Doe"
        assert customer.total_debt == 0
        assert customer.is_active is True

    def test_phone_uniqueness_per_tenant(self):
        """Verify phone uniqueness is enforced per tenant, but allowed across different tenants."""
        user_a = UserFactory()
        user_b = UserFactory()
        
        phone = "+250788111222"
        
        # 1. Create in Tenant A
        Customer.objects.create(tenant=user_a.tenant, name="C1", phone=phone)
        
        from django.db import transaction
        
        # 2. Creating same phone in Tenant A should Fail
        with transaction.atomic():
            with pytest.raises(IntegrityError):
                Customer.objects.create(tenant=user_a.tenant, name="C2", phone=phone)
            
        # 3. Same phone in Tenant B should Succeed
        customer_b = Customer.objects.create(tenant=user_b.tenant, name="C3", phone=phone)
        assert customer_b.id is not None

    def test_debt_adjustment_via_service(self):
        """Verify the service layer correctly updates both snapshot and ledger."""
        user = UserFactory()
        customer = Customer.objects.create(tenant=user.tenant, name="Debtor", phone="123")
        
        # 1. Borrowing 500
        CustomerService.adjust_debt(
            customer_id=customer.id,
            amount=500.00,
            record_type=DebtRecord.RecordType.CREDIT_SALE,
            user=user,
            reference="SALE-001"
        )
        
        customer.refresh_from_db()
        assert customer.total_debt == Decimal("500.00")
        assert customer.debt_history.count() == 1
        
        record = customer.debt_history.first()
        assert record.amount == Decimal("500.00")
        assert record.type == DebtRecord.RecordType.CREDIT_SALE

    def test_payment_recording(self):
        """Verify that record_payment correctly reduces debt."""
        user = UserFactory()
        customer = Customer.objects.create(tenant=user.tenant, name="Payer", phone="456", total_debt=Decimal("1000.00"))
        
        # 2. Pay 400
        CustomerService.record_payment(
            customer_id=customer.id,
            amount=400.00,
            user=user,
            method="MOMO",
            reference="TXN-PAY-123"
        )
        
        customer.refresh_from_db()
        assert customer.total_debt == Decimal("600.00")
        assert customer.debt_history.count() == 1
        
        record = customer.debt_history.first()
        assert record.amount == Decimal("-400.00")
        assert record.type == DebtRecord.RecordType.PAYMENT
        assert record.metadata["payment_method"] == "MOMO"

    def test_partial_vs_total_payment(self):
        """Explicitly verify partial vs total payment flows."""
        user = UserFactory()
        customer = Customer.objects.create(tenant=user.tenant, name="PartialPayer", phone="789", total_debt=Decimal("100.00"))
        
        # Partial
        CustomerService.record_payment(customer.id, 30.00, user)
        customer.refresh_from_db()
        assert customer.total_debt == Decimal("70.00")
        
        # Total
        CustomerService.record_payment(customer.id, 70.00, user)
        customer.refresh_from_db()
        assert customer.total_debt == Decimal("0.00")
