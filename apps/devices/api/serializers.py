from rest_framework import serializers

from apps.devices.models import RegisteredDevice


class RegisteredDeviceSerializer(serializers.ModelSerializer):
    class Meta:
        model = RegisteredDevice
        fields = [
            "id",
            "name",
            "device_type",
            "mac_address",
            "is_active",
            "is_online",
            "last_seen_at",
            "app_version",
            "created_at",
        ]
        read_only_fields = ["id", "is_online", "last_seen_at", "created_at"]
