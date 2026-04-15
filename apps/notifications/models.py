from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.core.models.base import SoftDeleteModel


class Notification(SoftDeleteModel):
    """
    Stores historical notification records for all channels.
    """

    class NotificationType(models.TextChoices):
        INFO = "INFO", _("Information")
        SUCCESS = "SUCCESS", _("Success")
        WARNING = "WARNING", _("Warning")
        CRITICAL = "CRITICAL", _("Critical")

    class Channel(models.TextChoices):
        EMAIL = "EMAIL", _("Email")
        WHATSAPP = "WHATSAPP", _("WhatsApp")
        IN_APP = "IN_APP", _("In-App")
        PUSH = "PUSH", _("Push Notification")

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="notifications",
        verbose_name=_("Tenant"),
        null=True,
        blank=True,
    )
    user = models.ForeignKey(
        "users.User",
        on_delete=models.CASCADE,
        related_name="notifications",
        verbose_name=_("Recipient"),
    )
    type = models.CharField(
        _("Type"),
        max_length=20,
        choices=NotificationType.choices,
        default=NotificationType.INFO,
    )
    channel = models.CharField(
        _("Channel"),
        max_length=20,
        choices=Channel.choices,
        default=Channel.IN_APP,
    )
    title = models.CharField(_("Title"), max_length=255)
    body = models.TextField(_("Body"))

    metadata = models.JSONField(_("Metadata"), default=dict, blank=True)
    read_at = models.DateTimeField(_("Read At"), null=True, blank=True)

    class Meta:
        verbose_name = _("Notification")
        verbose_name_plural = _("Notifications")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "read_at"]),
            models.Index(fields=["tenant", "type"]),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.title}"

    def mark_as_read(self):
        if not self.read_at:
            self.read_at = timezone.now()
            self.save(update_fields=["read_at"])


class NotificationPreference(models.Model):
    """
    User-specific preferences for notification delivery.
    """

    user = models.ForeignKey(
        "users.User",
        on_delete=models.CASCADE,
        related_name="notification_preferences",
        verbose_name=_("User"),
    )
    category = models.CharField(
        _("Category"),
        max_length=100,
        help_text=_("e.g. sale_completed, low_stock, login_alert"),
    )
    channel = models.CharField(
        _("Channel"),
        max_length=20,
        choices=Notification.Channel.choices,
    )
    is_enabled = models.BooleanField(_("Is Enabled"), default=True)

    class Meta:
        verbose_name = _("Notification Preference")
        verbose_name_plural = _("Notification Preferences")
        unique_together = ("user", "category", "channel")

    def __str__(self):
        return f"{self.user.email} - {self.category} ({self.channel})"


class Device(SoftDeleteModel):
    """
    Mobile/Web device registration for Push Notifications (FCM).
    """

    class DeviceType(models.TextChoices):
        ANDROID = "ANDROID", _("Android")
        IOS = "IOS", _("iOS")
        WEB = "WEB", _("Web")

    user = models.ForeignKey(
        "users.User",
        on_delete=models.CASCADE,
        related_name="devices",
        verbose_name=_("User"),
    )
    fcm_token = models.TextField(_("FCM Token"), unique=True)
    device_type = models.CharField(
        _("Device Type"),
        max_length=20,
        choices=DeviceType.choices,
        default=DeviceType.WEB,
    )
    is_active = models.BooleanField(_("Is Active"), default=True)

    class Meta:
        verbose_name = _("Device")
        verbose_name_plural = _("Devices")

    def __str__(self):
        return f"{self.user.email} - {self.device_type}"
