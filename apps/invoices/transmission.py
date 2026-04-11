from abc import ABC, abstractmethod
from django.core.mail import EmailMessage
from django.conf import settings
from django.utils.translation import gettext as _
import os

class BaseTransmitter(ABC):
    @abstractmethod
    def send(self, invoice, recipient, message_body=None):
        pass

class EmailInvoiceTransmitter(BaseTransmitter):
    def send(self, invoice, recipient, message_body=None):
        """
        Sends the invoice as an email attachment.
        """
        subject = _("Invoice %(number)s from %(tenant)s") % {
            "number": invoice.number,
            "tenant": invoice.tenant.name
        }
        
        email = EmailMessage(
            subject=subject,
            body=message_body or _("Please find your invoice attached."),
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient],
        )
        
        # Attach the file from URL (simpler for this demo: fetching content)
        # In production, we might send the link instead if the file is large
        import requests
        response = requests.get(invoice.file_url)
        content_type = "application/pdf" if invoice.document_type == "PDF" else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        
        email.attach(f"{invoice.number}.{invoice.document_type.lower()}", response.content, content_type)
        email.send()

class WhatsAppTransmitter(BaseTransmitter):
    def send(self, invoice, recipient, message_body=None):
        """
        Pluggable WhatsApp transmitter.
        Selects provider based on WHATSAPP_PROVIDER env var.
        """
        provider = os.getenv("WHATSAPP_PROVIDER", "MOCK")
        
        if provider == "TWILIO":
            return self._send_twilio(invoice, recipient, message_body)
        elif provider == "META":
            return self._send_meta(invoice, recipient, message_body)
        else:
            print(f"DEBUG: Mock WhatsApp sent to {recipient}: {invoice.file_url}")
            return True

    def _send_twilio(self, invoice, recipient, message_body):
        # Implementation for Twilio API
        pass

    def _send_meta(self, invoice, recipient, message_body):
        # Implementation for Meta WhatsApp Business API
        pass
