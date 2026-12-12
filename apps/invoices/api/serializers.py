from rest_framework import serializers

from apps.invoices.models import Invoice


class InvoiceSerializer(serializers.ModelSerializer):
    source_model = serializers.CharField(source="source_content_type.model", read_only=True)
    file_url = serializers.CharField(read_only=True)

    class Meta:
        model = Invoice
        fields = [
            "id",
            "number",
            "sequence",
            "source_model",
            "source_object_id",
            "file_url",
            "file_hash",
            "signature",
            "language",
            "document_type",
            "metadata",
            "created_at",
        ]
        read_only_fields = ["id", "number", "sequence", "file_url", "file_hash", "signature", "created_at"]


class InvoiceVerificationSerializer(serializers.Serializer):
    file = serializers.FileField()


class InvoiceGenerationSerializer(serializers.Serializer):
    source_content_type_id = serializers.IntegerField(required=False)
    source_model = serializers.ChoiceField(choices=["sale"], required=False, default="sale")
    source_object_id = serializers.UUIDField()
    language = serializers.ChoiceField(choices=["en", "fr", "sw", "ln"], default="en")
    document_type = serializers.ChoiceField(choices=["PDF", "EXCEL"], default="PDF")
