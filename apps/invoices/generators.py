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
    def generate(self, data, language="en", signature="", qr_payload: str = "") -> bytes:
        pass


def _pdf_escape(text: str) -> str:
    return str(text).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _build_fallback_pdf(data, signature: str = "", qr_payload: str = "") -> bytes:
    """
    Pure-Python vector PDF 1.4 generator used when WeasyPrint native libs
    (libpango/libgobject) are unavailable in the runtime container.
    """
    lines: list[tuple[int, str, bool]] = [
        (16, str(getattr(data, "tenant_name", "Biashara One")), True),
        (10, f"Invoice: {getattr(data, 'invoice_number', '')}    Date: {getattr(data, 'date', '')}", False),
        (10, f"Customer: {getattr(data, 'customer_name', 'Walk-in')}", False),
        (10, "-" * 72, False),
        (10, f"{'Item':34} {'Qty':>6} {'Price':>12} {'Subtotal':>14}", True),
        (10, "-" * 72, False),
    ]
    currency = getattr(data, "currency", "USD")
    for item in getattr(data, "items", []) or []:
        desc = str(getattr(item, "description", ""))[:33]
        qty = str(getattr(item, "quantity", 0))
        price = f"{float(getattr(item, 'unit_price', 0)):,.2f}"
        sub = f"{float(getattr(item, 'subtotal', 0)):,.2f}"
        lines.append((10, f"{desc:34} {qty:>6} {price:>12} {sub:>14}", False))

    lines.append((10, "-" * 72, False))
    total = f"{float(getattr(data, 'total_amount', 0)):,.2f}"
    lines.append((12, f"TOTAL ({currency}): {total}", True))
    if signature:
        lines.append((8, f"Verification Signature: {signature}", False))

    stream_cmds = ["BT"]
    y = 770
    for font_size, text, bold in lines:
        if y < 50:
            break
        font_key = "/F2" if bold else "/F1"
        stream_cmds.append(f"{font_key} {font_size} Tf")
        stream_cmds.append(f"1 0 0 1 48 {y} Tm")
        stream_cmds.append(f"({_pdf_escape(text)}) Tj")
        y -= font_size + 8
    stream_cmds.append("ET")
    if qr_payload:
        from apps.invoices.security import InvoiceSecurity

        matrix = InvoiceSecurity.generate_qr_matrix(qr_payload)
        if matrix:
            qr_size = 84.0
            rows = len(matrix)
            cell = qr_size / rows
            origin_x = 480.0
            origin_y = 60.0
            stream_cmds.append("0 0 0 rg")
            for r_idx, row in enumerate(matrix):
                for c_idx, filled in enumerate(row):
                    if filled:
                        x = origin_x + c_idx * cell
                        y_pos = origin_y + (rows - 1 - r_idx) * cell
                        stream_cmds.append(f"{x:.2f} {y_pos:.2f} {cell:.2f} {cell:.2f} re f")
    stream_bytes = "\n".join(stream_cmds).encode("latin-1", errors="replace")

    objs = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>\nendobj\n"
        ),
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Courier-Bold >>\nendobj\n",
        (
            f"6 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream\nendobj\n"
        ),
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objs:
        offsets.append(len(pdf))
        pdf.extend(obj)
    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "ascii"
        )
    )
    return bytes(pdf)


class PDFInvoiceGenerator(BaseGenerator):
    def generate(self, data, language="en", signature="", qr_payload: str = "") -> bytes:
        if HTML is None:
            return _build_fallback_pdf(data, signature=signature, qr_payload=qr_payload)

        from apps.invoices.security import InvoiceSecurity

        qr_svg = InvoiceSecurity.generate_qr_svg(qr_payload) if qr_payload else ""

        # Activate language context
        with translation.override(language):
            html_string = render_to_string(
                "invoices/invoice_modern.html",
                {
                    "data": data,
                    "language": language,
                    "signature": signature,
                    "qr_svg": qr_svg,
                },
            )

            # Use WeasyPrint to generate PDF in memory
            # Note: In production, ensure Inter/Roboto fonts are installed in the container
            buffer = io.BytesIO()
            HTML(string=html_string).write_pdf(buffer)
            return buffer.getvalue()


class ExcelInvoiceGenerator(BaseGenerator):
    def generate(self, data, language="en", signature="", qr_payload: str = "") -> bytes:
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
