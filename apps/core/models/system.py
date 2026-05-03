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
