import hmac
import hashlib
import json
from django.conf import settings

class InvoiceSecurity:
    """
    Handles hashing and digital signatures for invoices to ensure authenticity.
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
    def calculate_file_hash(file_content: bytes) -> str:
        """
        Calculates SHA256 hash of the document content.
        """
        return hashlib.sha256(file_content).hexdigest()
