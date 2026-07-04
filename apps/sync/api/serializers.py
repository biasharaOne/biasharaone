from rest_framework import serializers

from apps.sync.models import SyncSession


class SyncSessionSerializer(serializers.ModelSerializer):
    device_name = serializers.ReadOnlyField(source="device.name")

    class Meta:
        model = SyncSession
        fields = [
            "id",
            "device",
            "device_name",
            "status",
            "records_pushed",
            "records_pulled",
            "conflicts_detected",
            "started_at",
            "ended_at",
            "error_message",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]
