from rest_framework import serializers

from apps.notifications.models import Device
from apps.notifications.models import Notification
from apps.notifications.models import NotificationPreference


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            "id",
            "type",
            "channel",
            "title",
            "body",
            "metadata",
            "read_at",
            "created_at",
        ]
        read_only_fields = ["id", "type", "channel", "title", "body", "metadata", "created_at"]


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationPreference
        fields = ["id", "category", "channel", "is_enabled"]


class DeviceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Device
        fields = ["id", "fcm_token", "device_type", "is_active"]

    def create(self, validated_data):
        # Associate device with the current user
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)
