import hashlib
import hmac
import io
import json
from urllib.parse import urlencode

import qrcode
from django.conf import settings
from qrcode.image.svg import SvgPathImage


class InvoiceSecurity:
    """
    Handles hashing, digital signatures, and QR verification payloads for invoices and receipts.
    """

    @staticmethod
    def generate_signature(data: dict) -> str:
        """
        Generates an HMAC signature for the given data payload.
        """
        # Ensure consistent ordering for hashing
        payload = json.dumps(data, sort_keys=True).encode()
        secret = settings.SECRET_KEY.encode()

        return hmac.new(secret, payload, hashlib.sha256).hexdigest()

    @staticmethod
    def verify_signature(data: dict, signature: str) -> bool:
        """
        Verifies if the provided signature matches the data payload.
        """
        expected = InvoiceSecurity.generate_signature(data)
        return hmac.compare_digest(expected, signature)

    @staticmethod
    def generate_sale_signature(sale_id: str, tenant_id: str, total_amount: str) -> str:
        """
        Generates a deterministic HMAC signature for a POS sale receipt.
        """
        return InvoiceSecurity.generate_signature(
            {
                "sale_id": str(sale_id),
                "tenant": str(tenant_id),
                "total_amount": str(total_amount),
            }
        )

    @staticmethod
    def build_verification_url(doc_type: str, identifier: str, signature: str) -> str:
        """
        Builds a scannable public verification URL for an invoice or POS receipt.
        """
        base_url = getattr(settings, "FRONTEND_URL", "http://localhost:3001").rstrip("/")
        param_key = "number" if doc_type == "invoice" else "id"
        query = urlencode(
            {
                "type": doc_type,
                param_key: identifier,
                "sig": signature,
            }
        )
        return f"{base_url}/en/verify?{query}"

    @staticmethod
    def generate_qr_svg(payload: str) -> str:
        """
        Renders a QR code as an inline SVG string for HTML/WeasyPrint documents.
        """
        if not payload:
            return ""
        img = qrcode.make(payload, image_factory=SvgPathImage, box_size=4, border=1)
        buffer = io.BytesIO()
        img.save(buffer)
        return buffer.getvalue().decode("utf-8")

    @staticmethod
    def generate_qr_matrix(payload: str) -> list[list[bool]]:
        """
        Returns a 2D boolean matrix for drawing a QR code in pure-Python PDF streams.
        """
        if not payload:
            return []
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=1,
            border=1,
        )
        qr.add_data(payload)
        qr.make(fit=True)
        return qr.get_matrix()

    @staticmethod
    def calculate_file_hash(file_content: bytes) -> str:
        """
        Calculates SHA256 hash of the document content.
        """
        return hashlib.sha256(file_content).hexdigest()
