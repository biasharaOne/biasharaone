from django.contrib import admin

from apps.notifications.models import Device
from apps.notifications.models import Notification
from apps.notifications.models import NotificationPreference


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "title", "type", "channel", "read_at", "created_at")
    list_filter = ("type", "channel", "created_at", "tenant")
    search_fields = ("user__email", "title", "body")
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "created_at"


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):
    list_display = ("user", "category", "channel", "is_enabled")
    list_filter = ("channel", "category", "is_enabled")
    search_fields = ("user__email", "category")


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ("user", "device_type", "is_active", "created_at")
    list_filter = ("device_type", "is_active")
    search_fields = ("user__email", "fcm_token")
    readonly_fields = ("created_at", "updated_at")
