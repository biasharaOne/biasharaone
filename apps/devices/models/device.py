from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models.base import BaseModel


class RegisteredDevice(BaseModel):
    """
    Physical hardware (e.g., local Raspberry Pi servers or tablets) deployed at merchant sites.
    """
    class DeviceType(models.TextChoices):
        LOCAL_SERVER = "LOCAL_SERVER", _("Local Server (Raspberry Pi)")
        POS_TABLET = "POS_TABLET", _("POS Tablet")
        MOBILE_PHONE = "MOBILE_PHONE", _("Mobile Phone")

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="devices",
    )
    name = models.CharField(_("Device Name"), max_length=100)
    device_type = models.CharField(_("Device Type"), max_length=20, choices=DeviceType.choices)
    mac_address = models.CharField(_("MAC Address / Hardware ID"), max_length=100, unique=True)
    
    is_active = models.BooleanField(_("Is Active"), default=True)
    is_online = models.BooleanField(_("Is Online"), default=False)
    last_seen_at = models.DateTimeField(_("Last Seen At"), null=True, blank=True)
    
    app_version = models.CharField(_("App Version"), max_length=50, blank=True)

    class Meta:
        verbose_name = _("Registered Device")
        verbose_name_plural = _("Registered Devices")
        indexes = [
            models.Index(fields=["tenant", "is_active"]),
            models.Index(fields=["mac_address"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.get_device_type_display()})"
