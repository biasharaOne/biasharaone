from django.contrib import admin

from .models.audit import AuditLog
from .models.system import PlatformSettings
from .models.system import SystemMetric


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("action", "content_type", "object_id", "user", "tenant", "created_at")
    list_filter = ("action", "tenant", "content_type", "created_at")
    search_fields = ("object_id", "user__email", "change_set")
    readonly_fields = (
        "tenant",
        "user",
        "action",
        "content_type",
        "object_id",
        "change_set",
        "ip_address",
        "user_agent",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(SystemMetric)
class SystemMetricAdmin(admin.ModelAdmin):
    pass


@admin.register(PlatformSettings)
class PlatformSettingsAdmin(admin.ModelAdmin):
    pass
