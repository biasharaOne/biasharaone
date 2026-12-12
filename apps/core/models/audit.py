from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models.base import BaseModel


class AuditLog(BaseModel):
    """
    Centralized audit logging for multi-tenant accountability.
    Tracks CRUD actions, the user responsible, and the exact changeset.
    """

    class Action(models.TextChoices):
        CREATE = "CREATE", _("Create")
        UPDATE = "UPDATE", _("Update")
        DELETE = "DELETE", _("Delete")
        RESTORE = "RESTORE", _("Restore")
        SYSTEM = "SYSTEM", _("System Action")
        LOGIN = "LOGIN", _("User Login")
        LOGOUT = "LOGOUT", _("User Logout")
        LOGIN_FAILED = "LOGIN_FAILED", _("Login Failed")

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="audit_logs",
        verbose_name=_("Tenant"),
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
        verbose_name=_("User"),
    )

    action = models.CharField(
        max_length=20,
        choices=Action.choices,
        verbose_name=_("Action"),
    )

    # Generic Foreign Key to audited object
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        verbose_name=_("Content Type"),
    )
    object_id = models.UUIDField(verbose_name=_("Object ID"))
    content_object = GenericForeignKey("content_type", "object_id")

    # Store changes as JSON: {field_name: [old_value, new_value]}
    change_set = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_("Change Set"),
    )

    # Forensic context
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name=_("IP Address"),
    )
    user_agent = models.TextField(
        null=True,
        blank=True,
        verbose_name=_("User Agent"),
    )

    class Meta:
        verbose_name = _("Audit Log")
        verbose_name_plural = _("Audit Logs")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["content_type", "object_id"]),
            models.Index(fields=["tenant", "created_at"]),
        ]

    def __str__(self):
        return f"{self.action} on {self.content_type} ({self.object_id}) by {self.user or 'System'}"
