import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from apps.users.tests.factories import UserFactory
from apps.sales.tests.factories import SaleFactory
from apps.invoices.tests.factories import InvoiceFactory
from apps.tenants.models import TenantBusinessProfile
from unittest.mock import patch

@pytest.mark.django_db
class TestInvoiceAPI:
    def setup_method(self):
        self.client = APIClient()
        self.user = UserFactory()
        self.tenant = self.user.tenant
        self.client.force_authenticate(user=self.user)
        
        # Ensure tenant has a profile
        TenantBusinessProfile.objects.get_or_create(
            tenant=self.tenant
        )

    def test_generate_from_sale(self):
        sale = SaleFactory(tenant=self.tenant)
        url = reverse("api:invoices:invoice-generate", kwargs={"version": "v1"})
        
        from django.contrib.contenttypes.models import ContentType
        ct = ContentType.objects.get_for_model(sale)
        
        data = {
            "source_content_type_id": ct.id,
            "source_object_id": str(sale.id),
            "language": "en"
        }
        
        with patch("apps.invoices.services.InvoiceService.generate_invoice") as mock_gen:
            mock_gen.return_value = InvoiceFactory(tenant=self.tenant, source_object=sale)
            response = self.client.post(url, data)
            
            assert response.status_code == status.HTTP_201_CREATED
            mock_gen.assert_called_once()

    def test_verify_authentic_invoice(self):
        invoice = InvoiceFactory(tenant=self.tenant)
        url = reverse("api:invoices:invoice-verify", kwargs={"version": "v1"})
        
        # Test needs actual file upload
        from django.core.files.uploadedfile import SimpleUploadedFile
        pdf_file = SimpleUploadedFile("invoice.pdf", b"fake pdf content", content_type="application/pdf")
        
        with patch("apps.invoices.security.InvoiceSecurity.calculate_file_hash", return_value=invoice.file_hash):
            response = self.client.post(url, {"file": pdf_file}, format="multipart")
            
            assert response.status_code == status.HTTP_200_OK
            assert response.data["authentic"] is True

    def test_verify_fake_invoice(self):
        url = reverse("api:invoices:invoice-verify", kwargs={"version": "v1"})
        from django.core.files.uploadedfile import SimpleUploadedFile
        pdf_file = SimpleUploadedFile("fake.pdf", b"fake content", content_type="application/pdf")
        
        response = self.client.post(url, {"file": pdf_file}, format="multipart")
        
        # authentic=False returns HTTP_400 because not found in our view logic
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data["authentic"] is False

    @patch("apps.invoices.transmission.EmailInvoiceTransmitter.send")
    def test_send_invoice(self, mock_send):
        invoice = InvoiceFactory(tenant=self.tenant)
        url = reverse("api:invoices:invoice-send", kwargs={"version": "v1", "pk": str(invoice.id)})
        
        mock_send.return_value = True
        response = self.client.post(url, {"channel": "email", "recipient": "test@example.com"})
        
        assert response.status_code == status.HTTP_200_OK
        mock_send.assert_called_once()
