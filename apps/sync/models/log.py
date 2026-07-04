from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models.base import BaseModel


class SyncSession(BaseModel):
    """
    Logs every sync attempt made by an offline-first PWA or Local Server.
    """
    class Status(models.TextChoices):
        SUCCESS = "SUCCESS", _("Success")
        FAILED = "FAILED", _("Failed")
        PARTIAL = "PARTIAL", _("Partial Success (Conflicts)")

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="sync_sessions",
    )
    device = models.ForeignKey(
        "devices.RegisteredDevice",
        on_delete=models.SET_NULL,
        null=True,
        related_name="sync_sessions",
    )
    status = models.CharField(_("Status"), max_length=20, choices=Status.choices)
    
    records_pushed = models.IntegerField(_("Records Pushed"), default=0)
    records_pulled = models.IntegerField(_("Records Pulled"), default=0)
    conflicts_detected = models.IntegerField(_("Conflicts Detected"), default=0)
    
    started_at = models.DateTimeField(_("Started At"))
    ended_at = models.DateTimeField(_("Ended At"), null=True, blank=True)
    
    error_message = models.TextField(_("Error Message"), blank=True)

    class Meta:
        verbose_name = _("Sync Session")
        verbose_name_plural = _("Sync Sessions")
        ordering = ["-started_at"]

    def __str__(self):
        return f"Sync Session #{self.id} for {self.device.name if self.device else 'Unknown'} - {self.status}"
