import pytest
from apps.invoices.security import InvoiceSecurity
from django.conf import settings

def test_calculate_file_hash():
    content = b"Boutika Invoice Content"
    import hashlib
    expected = hashlib.sha256(content).hexdigest()
    assert InvoiceSecurity.calculate_file_hash(content) == expected

def test_generate_signature_consistency():
    data = {"number": "INV-001", "tenant": "123"}
    sig1 = InvoiceSecurity.generate_signature(data)
    sig2 = InvoiceSecurity.generate_signature(data)
    
    assert sig1 == sig2
    assert len(sig1) == 64  # Hex HMAC-SHA256 is 64 chars

def test_generate_signature_different_data():
    sig1 = InvoiceSecurity.generate_signature({"number": "INV-001"})
    sig2 = InvoiceSecurity.generate_signature({"number": "INV-002"})
    
    assert sig1 != sig2

def test_generate_signature_uses_secret_key(settings):
    data = {"number": "INV-001"}
    
    settings.SECRET_KEY = "key-1"
    sig1 = InvoiceSecurity.generate_signature(data)
    
    settings.SECRET_KEY = "key-2"
    sig2 = InvoiceSecurity.generate_signature(data)
    
    assert sig1 != sig2
