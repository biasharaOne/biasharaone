from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models.base import BaseModel
from apps.core.utils import tenant_directory_path


class Invoice(BaseModel):
    """
    Record of a generated invoice document.
    Links to Sales, Payments, or DebtRecords via GenericForeignKey.
    """

    class DocumentType(models.TextChoices):
        PDF = "PDF", _("PDF Document")
        EXCEL = "EXCEL", _("Excel Spreadsheet")

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="generated_invoices",
        verbose_name=_("Tenant"),
    )

    # Generic Link to Sale, Payment, or DebtRecord
    source_content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    source_object_id = models.UUIDField()
    source_object = GenericForeignKey("source_content_type", "source_object_id")


    number = models.CharField(_("Invoice Number"), max_length=100, unique=True)
    sequence = models.PositiveIntegerField(_("Sequence Number"))

    file = models.FileField(
        _("Invoice File"),
        upload_to=tenant_directory_path,
        null=True,
        blank=True,
    )
    file_hash = models.CharField(_("File Hash (SHA256)"), max_length=64)
    signature = models.TextField(_("Digital Signature"), help_text=_("HMAC verification signature"))

    language = models.CharField(_("Language"), max_length=10, default="en")
    document_type = models.CharField(
        _("Document Type"),
        max_length=10,
        choices=DocumentType.choices,
        default=DocumentType.PDF,
    )

    metadata = models.JSONField(_("Metadata"), default=dict, blank=True)

    class Meta:
        verbose_name = _("Invoice")
        verbose_name_plural = _("Invoices")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "number"]),
            models.Index(fields=["source_content_type", "source_object_id"]),
        ]

    @property
    def file_url(self) -> str:
        """
        Backward compatibility for when this was a field.
        """
        return self.file.url if self.file else ""

    def __str__(self):
        return self.number


class InvoiceNumberSequence(models.Model):
    """
    Table-based counter to ensure sequential invoice numbering per tenant.
    """

    tenant = models.OneToOneField(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="invoice_sequence",
    )
    last_value = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = _("Invoice Sequence")
        verbose_name_plural = _("Invoice Sequences")

    def __str__(self):
        return f"Sequence for {self.tenant.name}: {self.last_value}"
