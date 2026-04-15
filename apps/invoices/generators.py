from abc import ABC
from abc import abstractmethod

from django.template.loader import render_to_string
from django.utils import translation

try:
    from weasyprint import HTML
except (ImportError, OSError):
    HTML = None

import io

try:
    import xlsxwriter
except ImportError:
    # Minimal mock to allow patching in tests
    class MockXlsxWriter:
        def Workbook(self, *args, **kwargs):  # noqa: N802
            pass

    xlsxwriter = MockXlsxWriter


class BaseGenerator(ABC):
    @abstractmethod
    def generate(self, data, language="en", signature="") -> bytes:
        pass


class PDFInvoiceGenerator(BaseGenerator):
    def generate(self, data, language="en", signature="") -> bytes:
        # Activate language context
        with translation.override(language):
            html_string = render_to_string(
                "invoices/invoice_modern.html",
                {"data": data, "language": language, "signature": signature},
            )

            # Use WeasyPrint to generate PDF in memory
            # Note: In production, ensure Inter/Roboto fonts are installed in the container
            buffer = io.BytesIO()
            HTML(string=html_string).write_pdf(buffer)
            return buffer.getvalue()


class ExcelInvoiceGenerator(BaseGenerator):
    def generate(self, data, language="en", signature="") -> bytes:
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output)
        worksheet = workbook.add_worksheet()

        # Add some basic styling
        bold = workbook.add_format({"bold": True})
        money = workbook.add_format({"num_format": "#,##0.00"})

        # Header
        worksheet.write("A1", data.tenant_name, bold)
        worksheet.write("A2", "Invoice: " + data.invoice_number)
        worksheet.write("A3", "Date: " + data.date)

        # Table Header
        worksheet.write("A5", "Description", bold)
        worksheet.write("B5", "Qty", bold)
        worksheet.write("C5", "Price", bold)
        worksheet.write("D5", "Total", bold)

        # Items
        row = 5
        for item in data.items:
            worksheet.write(row, 0, item.description)
            worksheet.write(row, 1, item.quantity)
            worksheet.write(row, 2, item.unit_price, money)
            worksheet.write(row, 3, item.subtotal, money)
            row += 1

        # Totals
        row += 1
        worksheet.write(row, 2, "Total Amount:", bold)
        worksheet.write(row, 3, data.total_amount, money)

        # Footer
        row += 2
        worksheet.write(row, 0, "Verification Code: " + signature)

        workbook.close()
        return output.getvalue()
