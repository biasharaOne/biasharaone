from rest_framework import serializers

from apps.core.models.system import PlatformSettings


class PlatformSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlatformSettings
        fields = [
            "maintenance_mode",
            "public_registration",
            "default_currency",
            "support_email",
            "force_mfa_admins",
            "session_ip_locking",
            "admin_password_expiry_days",
            "primary_alert_email",
            "slack_webhook_url",
        ]
