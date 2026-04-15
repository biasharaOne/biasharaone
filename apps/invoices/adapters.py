from abc import ABC
from abc import abstractmethod
from dataclasses import dataclass
from dataclasses import field
from decimal import Decimal


@dataclass
class InvoiceItemData:
    description: str
    quantity: Decimal
    unit_price: Decimal
    subtotal: Decimal


@dataclass
class InvoiceData:
    tenant_name: str
    tenant_profile: dict
    customer_name: str
    customer_details: dict
    invoice_number: str
    date: str
    currency: str
    total_amount: Decimal
    paid_amount: Decimal
    balance_due: Decimal
    items: list[InvoiceItemData] = field(default_factory=list)
    payment_method: str = "N/A"
    reference: str = ""


class BaseInvoiceAdapter(ABC):
    @abstractmethod
    def get_data(self, obj) -> InvoiceData:
        pass


class SaleInvoiceAdapter(BaseInvoiceAdapter):
    def get_data(self, sale) -> InvoiceData:
        items = [
            InvoiceItemData(
                description=str(item.variant),
                quantity=item.quantity,
                unit_price=item.unit_price,
                subtotal=item.subtotal,
            )
            for item in sale.items.all()
        ]

        profile = {}
        if hasattr(sale.tenant, "business_profile"):
            p = sale.tenant.business_profile
            profile = {
                "address": p.address,
                "phone": p.phone,
                "email": p.email,
                "tax_id": p.tax_id,
                "logo_url": p.logo.url if p.logo else None,
            }

        return InvoiceData(
            tenant_name=sale.tenant.name,
            tenant_profile=profile,
            customer_name=sale.customer.name if sale.customer else "Walk-in Customer",
            customer_details={"phone": sale.customer.phone if sale.customer else ""},
            invoice_number="",  # Assigned during generation
            date=sale.created_at.strftime("%Y-%m-%d"),
            currency=sale.currency,
            total_amount=sale.total_amount,
            paid_amount=sale.paid_amount,
            balance_due=sale.total_amount - sale.paid_amount,
            items=items,
            payment_method=sale.payment_method,
            reference=sale.reference,
        )


# Adapters for Payment and DebtRecord will be implemented similarly
