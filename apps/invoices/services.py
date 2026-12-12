from django.contrib.contenttypes.models import ContentType
from django.db import transaction

from .adapters import SaleInvoiceAdapter
from .models import Invoice
from .models import InvoiceNumberSequence
from .security import InvoiceSecurity


class InvoiceService:
    """
    Orchestrator for invoice generation, storage, and metadata signing.
    """

    @staticmethod
    def get_adapter(obj):
        from apps.sales.models import Sale

        if isinstance(obj, Sale):
            return SaleInvoiceAdapter()
        # Add other adapters here
        msg = f"Unsuported object type for invoicing: {type(obj)}"
        raise ValueError(msg)

    @classmethod
    @transaction.atomic
    def generate_invoice(cls, obj, language="en", doc_type=Invoice.DocumentType.PDF):
        tenant = obj.tenant
        adapter = cls.get_adapter(obj)
        data = adapter.get_data(obj)

        # 1. Sequential Numbering
        sequence_obj, _ = InvoiceNumberSequence.objects.select_for_update().get_or_create(tenant=tenant)
        sequence_obj.last_value += 1
        sequence_obj.save()

        # Format: TENANT-YEAR-0000X
        invoice_number = f"{tenant.subdomain.upper()}-{data.date[:4]}-{sequence_obj.last_value:05d}"
        data.invoice_number = invoice_number

        # 2. Generation logic
        from .generators import ExcelInvoiceGenerator
        from .generators import PDFInvoiceGenerator

        # Decide which generator to use
        generator = PDFInvoiceGenerator() if doc_type == Invoice.DocumentType.PDF else ExcelInvoiceGenerator()

        # We need a signature for the footer BEFORE final generation
        # To make it consistent, we generate a signature for the invoice number + tenant + source
        pre_sig = InvoiceSecurity.generate_signature(
            {
                "number": invoice_number,
                "tenant": str(tenant.id),
                "source_id": str(obj.id),
            },
        )
        qr_payload = InvoiceSecurity.build_verification_url("invoice", invoice_number, pre_sig)

        file_content = generator.generate(
            data,
            language=language,
            signature=pre_sig,
            qr_payload=qr_payload,
        )

        # 3. Final Security Audit
        file_hash = InvoiceSecurity.calculate_file_hash(file_content)

        # 4. Save Record
        from django.core.files.base import ContentFile

        invoice = Invoice.objects.create(
            tenant=tenant,
            source_content_type=ContentType.objects.get_for_model(obj),
            source_object_id=obj.id,
            number=invoice_number,
            sequence=sequence_obj.last_value,
            file_hash=file_hash,
            signature=pre_sig,
            language=language,
            document_type=doc_type,
            metadata={"source_ref": getattr(obj, "reference", "")},
        )

        ext = doc_type.lower()
        invoice.file.save(f"{invoice_number}.{ext}", ContentFile(file_content))
        invoice.save()

        return invoice
