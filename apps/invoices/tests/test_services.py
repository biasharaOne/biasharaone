import pytest
from unittest.mock import patch, MagicMock
from apps.invoices.services import InvoiceService
from apps.invoices.models import Invoice, InvoiceNumberSequence
from apps.sales.tests.factories import SaleFactory
from apps.invoices.tests.factories import InvoiceNumberSequenceFactory

@pytest.mark.django_db
class TestInvoiceService:
    @patch("apps.invoices.generators.PDFInvoiceGenerator.generate")
    @patch("apps.invoices.storage.InvoiceStorageService.save_file")
    def test_generate_invoice_for_sale(self, mock_save, mock_generate):
        # Setup
        sale = SaleFactory()
        mock_generate.return_value = b"fake pdf content"
        mock_save.return_value = "https://cdn.com/inv1.pdf"
        
        # Test
        invoice = InvoiceService.generate_invoice(sale, language="fr")
        
        # Verify
        assert invoice.number.startswith(f"{sale.tenant.subdomain.upper()}")
        assert invoice.language == "fr"
        assert invoice.file_url == "https://cdn.com/inv1.pdf"
        assert invoice.source_object == sale
        
        mock_generate.assert_called_once()
        mock_save.assert_called_once()

    def test_sequential_numbering_isolation(self):
        # Setup two different tenants
        sale1 = SaleFactory()
        sale2 = SaleFactory()
        
        with patch("apps.invoices.generators.PDFInvoiceGenerator.generate", return_value=b""), \
             patch("apps.invoices.storage.InvoiceStorageService.save_file", return_value=""):
            
            inv1 = InvoiceService.generate_invoice(sale1)
            inv2 = InvoiceService.generate_invoice(sale2)
            inv1_bis = InvoiceService.generate_invoice(sale1)
            
            assert inv1.sequence == 1
            assert inv2.sequence == 1
            assert inv1_bis.sequence == 2
            
            assert inv1.number != inv2.number
            assert inv1.number.split("-")[-1] == "00001"
            assert inv1_bis.number.split("-")[-1] == "00002"

    def test_unsupported_object_type(self):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user = User(email="test@example.com")
        
        with pytest.raises(ValueError, match="Unsuported object type"):
            InvoiceService.generate_invoice(user)
