from unittest.mock import MagicMock
from unittest.mock import patch

from apps.invoices.adapters import InvoiceData
from apps.invoices.generators import ExcelInvoiceGenerator
from apps.invoices.generators import PDFInvoiceGenerator


class TestInvoiceGenerators:
    def test_invoice_data_validation(self):
        data = InvoiceData(
            tenant_name="Test Tenant",
            tenant_profile={},
            customer_name="Test Client",
            customer_details={},
            invoice_number="INV-001",
            date="2026-04-11",
            items=[],
            total_amount=100.0,
            paid_amount=0,
            balance_due=100,
            currency="USD",
        )
        assert data.invoice_number == "INV-001"

    @patch("apps.invoices.generators.HTML")
    @patch("apps.invoices.generators.render_to_string")
    def test_pdf_generator_calls_weasyprint(self, mock_render, mock_html_cls):
        # Setup
        mock_render.return_value = "<html>Test</html>"
        mock_html = MagicMock()
        mock_html_cls.return_value = mock_html

        generator = PDFInvoiceGenerator()
        data = MagicMock(spec=InvoiceData)
        data.tenant_name = "Test Tenant"
        data.invoice_number = "INV-001"
        data.date = "2026-04-11"
        data.items = []
        data.total_amount = 100.0

        # Test
        generator.generate(data, language="fr", signature="sig-123")

        # Verify
        mock_render.assert_called_once()
        args, kwargs = mock_render.call_args
        # context is the second positional argument or passed via kwargs
        context = args[1] if len(args) > 1 else kwargs.get("context", {})
        assert context["language"] == "fr"
        assert context["signature"] == "sig-123"

        mock_html_cls.assert_called_once_with(string="<html>Test</html>")
        mock_html.write_pdf.assert_called_once()

    @patch("apps.invoices.generators.xlsxwriter.Workbook")
    def test_excel_generator_calls_xlsxwriter(self, mock_workbook_cls):
        # Setup
        mock_workbook = MagicMock()
        mock_workbook_cls.return_value = mock_workbook

        generator = ExcelInvoiceGenerator()
        data = MagicMock(spec=InvoiceData)
        data.tenant_name = "Test Tenant"
        data.invoice_number = "INV-001"
        data.date = "2026-04-11"
        data.items = []
        data.total_amount = 100.0

        # Test
        generator.generate(data)

        # Verify
        mock_workbook_cls.assert_called_once()
        mock_workbook.add_worksheet.assert_called()
        mock_workbook.close.assert_called_once()

    def test_fallback_pdf_embeds_qr_vector_commands(self):
        from apps.invoices.generators import _build_fallback_pdf

        data = InvoiceData(
            tenant_name="Test Tenant",
            tenant_profile={},
            customer_name="Test Client",
            customer_details={},
            invoice_number="INV-002",
            date="2026-12-12",
            items=[],
            total_amount=50.0,
            paid_amount=50.0,
            balance_due=0.0,
            currency="USD",
        )
        pdf_bytes = _build_fallback_pdf(
            data,
            signature="abc123",
            qr_payload="http://localhost:3001/en/verify?type=invoice&number=INV-002&sig=abc123",
        )
        assert pdf_bytes.startswith(b"%PDF-1.4")
        assert b"re f" in pdf_bytes
