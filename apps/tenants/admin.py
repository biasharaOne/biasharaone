from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models.tenant import Tenant

# Senior-Level Branding Registry
admin.site.site_header = _("Boutika Commerce Platform")
admin.site.site_title = _("Boutika Admin Portal")
admin.site.index_title = _("Platform Administration")


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ("name", "subdomain", "base_currency", "current_exchange_rate", "is_active", "created_at")
    list_filter = ("is_active", "base_currency", "created_at")
    search_fields = ("name", "subdomain")
    prepopulated_fields = {"subdomain": ("name",)}
    readonly_fields = ("id", "created_at", "updated_at", "deleted_at")

    fieldsets = (
        (
            _("Company Profile"),
            {
                "fields": ("name", "subdomain", "is_active"),
            },
        ),
        (
            _("Financial Configuration"),
            {
                "fields": ("base_currency", "current_exchange_rate", "settings"),
            },
        ),
        (
            _("System Metadata"),
            {
                "classes": ("collapse",),
                "fields": ("id", "created_at", "updated_at", "deleted_at"),
            },
        ),
    )
