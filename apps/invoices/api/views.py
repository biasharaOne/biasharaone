from typing import TYPE_CHECKING

from django.contrib.contenttypes.models import ContentType
from django.shortcuts import get_object_or_404
from rest_framework import mixins
from rest_framework import permissions
from rest_framework import status
from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.invoices.models import Invoice
from apps.invoices.security import InvoiceSecurity
from apps.invoices.services import InvoiceService
from apps.invoices.transmission import EmailInvoiceTransmitter

from .serializers import InvoiceGenerationSerializer
from .serializers import InvoiceSerializer
from .serializers import InvoiceVerificationSerializer

if TYPE_CHECKING:
    from apps.users.models.user import User as BiasharaUser


class InvoiceViewSet(mixins.CreateModelMixin, viewsets.ReadOnlyModelViewSet):
    """
    API for generating, verifying, and transmitting invoices.
    Restricted to authenticated Merchants and System Admins.
    """

    queryset = Invoice.objects.all()
    serializer_class = InvoiceSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["document_type"]
    search_fields = ["number"]
    ordering_fields = ["issue_date", "due_date", "total_amount", "created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        # Enforce tenant isolation
        from typing import cast

        user = cast("BiasharaUser", self.request.user)
        return super().get_queryset().filter(tenant=user.tenant).select_related("source_content_type")

    def create(self, request, *args, **kwargs):
        serializer = InvoiceGenerationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        ct_id = serializer.validated_data.get("source_content_type_id")
        if ct_id:
            ct = get_object_or_404(ContentType, id=ct_id)
        else:
            from apps.sales.models import Sale

            ct = ContentType.objects.get_for_model(Sale)
        model_class = ct.model_class()
        if not model_class:
            return Response({"detail": "Invalid content type"}, status=status.HTTP_400_BAD_REQUEST)

        obj = get_object_or_404(model_class, id=serializer.validated_data["source_object_id"])

        # Verify ownership
        if getattr(obj, "tenant", None) != request.user.tenant:
            return Response({"detail": "Unauthorized"}, status=status.HTTP_403_FORBIDDEN)

        invoice = InvoiceService.generate_invoice(
            obj,
            language=serializer.validated_data["language"],
            doc_type=serializer.validated_data["document_type"],
        )

        return Response(InvoiceSerializer(invoice).data, status=status.HTTP_201_CREATED)


class InvoiceVerificationAPIView(APIView):
    """
    Verifies the authenticity of an invoice (uploaded file via POST or QR link via GET)
    or a POS receipt (QR link via GET).
    """

    def get_permissions(self):
        if self.request.method == "GET":
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def get(self, request, *args, **kwargs):
        doc_type = request.query_params.get("type", "invoice")
        sig = (request.query_params.get("sig") or "").strip()

        if doc_type == "invoice":
            number = (request.query_params.get("number") or "").strip()
            if not number or not sig:
                return Response(
                    {"authentic": False, "message": "Invoice number and signature are required."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            invoice = Invoice.objects.select_related("tenant").filter(number=number).first()
            if not invoice:
                return Response(
                    {"authentic": False, "message": "Invoice not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            expected_payload = {
                "number": invoice.number,
                "tenant": str(invoice.tenant_id),
                "source_id": str(invoice.source_object_id),
            }
            if not InvoiceSecurity.verify_signature(expected_payload, sig) or invoice.signature != sig:
                return Response(
                    {"authentic": False, "message": "Invalid invoice signature."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            return Response(
                {
                    "authentic": True,
                    "type": "invoice",
                    "document": {
                        "number": invoice.number,
                        "tenant_name": invoice.tenant.name,
                        "created_at": invoice.created_at,
                        "document_type": invoice.document_type,
                        "signature": invoice.signature,
                    },
                    "message": "Invoice verified successfully.",
                }
            )

        if doc_type == "receipt":
            from apps.sales.models import Sale

            sale_id = (request.query_params.get("id") or "").strip()
            if not sale_id or not sig:
                return Response(
                    {"authentic": False, "message": "Receipt ID and signature are required."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            sale = Sale.objects.select_related("tenant", "customer").filter(id=sale_id).first()
            if not sale:
                return Response(
                    {"authentic": False, "message": "Receipt not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            expected_sig = InvoiceSecurity.generate_sale_signature(
                sale_id=str(sale.id),
                tenant_id=str(sale.tenant_id),
                total_amount=f"{sale.total_amount:.2f}",
            )
            if not InvoiceSecurity.verify_signature(
                {
                    "sale_id": str(sale.id),
                    "tenant": str(sale.tenant_id),
                    "total_amount": f"{sale.total_amount:.2f}",
                },
                sig,
            ):
                return Response(
                    {"authentic": False, "message": "Invalid receipt signature."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            return Response(
                {
                    "authentic": True,
                    "type": "receipt",
                    "document": {
                        "id": str(sale.id),
                        "reference": sale.reference,
                        "tenant_name": sale.tenant.name,
                        "customer_name": sale.customer.name if sale.customer else "Walk-in Client",
                        "total_amount": str(sale.total_amount),
                        "paid_amount": str(sale.paid_amount),
                        "currency": sale.currency,
                        "payment_method": sale.payment_method,
                        "status": sale.status,
                        "created_at": sale.created_at,
                        "signature": expected_sig,
                    },
                    "message": "Receipt verified successfully.",
                }
            )

        return Response(
            {"authentic": False, "message": "Unsupported verification document type."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    def post(self, request, *args, **kwargs):
        serializer = InvoiceVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        file_obj = serializer.validated_data["file"]
        file_content = file_obj.read()
        file_hash = InvoiceSecurity.calculate_file_hash(file_content)

        # Find the invoice by hash
        invoice = Invoice.objects.filter(file_hash=file_hash).first()

        if not invoice:
            return Response(
                {
                    "authentic": False,
                    "message": "This file was not generated by our system or has been modified.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "authentic": True,
                "invoice": InvoiceSerializer(invoice).data,
                "message": "Invoice verified successfully.",
            },
        )


class InvoiceDeliveryAPIView(APIView):
    """
    Sends the invoice via email or WhatsApp.
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk, *args, **kwargs):
        from typing import cast

        user = cast("BiasharaUser", request.user)
        invoice = get_object_or_404(Invoice, pk=pk, tenant=user.tenant)

        channel = request.data.get("channel", "email")
        recipient = request.data.get("recipient")

        if not recipient:
            return Response({"detail": "Recipient required"}, status=status.HTTP_400_BAD_REQUEST)

        if channel == "email":
            EmailInvoiceTransmitter().send(invoice, recipient)
            return Response(status=status.HTTP_204_NO_CONTENT)
        if channel == "whatsapp":
            # Transmission logic...
            return Response(status=status.HTTP_204_NO_CONTENT)

        return Response({"detail": "Invalid channel"}, status=status.HTTP_400_BAD_REQUEST)
