from django.db import models
from django.utils.translation import gettext_lazy as _
from apps.core.models.base import BaseModel

class SystemMetric(BaseModel):
    """
    Stores historical system telemetry data for platform monitoring.
    """
    cpu_percent = models.FloatField(verbose_name=_("CPU Utilization (%)"))
    memory_percent = models.FloatField(verbose_name=_("Memory Utilization (%)"))
    latency_ms = models.IntegerField(verbose_name=_("Database Latency (ms)"))

    class Meta:
        verbose_name = _("System Metric")
        verbose_name_plural = _("System Metrics")
        ordering = ["-created_at"]

    def __str__(self):
        return f"Metrics at {self.created_at}: CPU {self.cpu_percent}%, Mem {self.memory_percent}%"

class PlatformSettings(BaseModel):
    """
    Singleton model for global platform governance and settings.
    """
    # General
    maintenance_mode = models.BooleanField(default=False, verbose_name=_("Maintenance Mode"))
    public_registration = models.BooleanField(default=True, verbose_name=_("Public Registration"))
    default_currency = models.CharField(max_length=10, default="USD", verbose_name=_("Default Currency"))
    support_email = models.EmailField(default="support@biashara.io", verbose_name=_("Support Email"))
    
    # Security
    force_mfa_admins = models.BooleanField(default=True, verbose_name=_("Force MFA for Admins"))
    session_ip_locking = models.BooleanField(default=False, verbose_name=_("Session IP Locking"))
    admin_password_expiry_days = models.IntegerField(default=90, verbose_name=_("Admin Password Expiry (Days)"))
    
    # Notifications
    primary_alert_email = models.EmailField(default="alerts@biashara.io", verbose_name=_("Primary Alert Email"))
    slack_webhook_url = models.URLField(blank=True, null=True, verbose_name=_("Slack Webhook URL"))

    class Meta:
        verbose_name = _("Platform Setting")
        verbose_name_plural = _("Platform Settings")

    def __str__(self):
        return "Global Platform Settings"

    def save(self, *args, **kwargs):
        # Ensure only one instance exists
        if not self.pk and PlatformSettings.objects.exists():
            return
        super().save(*args, **kwargs)
        from django.core.cache import cache
        cache.delete("global:platform_settings")

    @classmethod
    def get_settings(cls):
        from django.core.cache import cache
        cache_key = "global:platform_settings"
        settings = cache.get(cache_key)
        if not settings:
            settings, _ = cls.objects.get_or_create(pk=1)
            cache.set(cache_key, settings, timeout=None)
        return settings
