from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import Customer



@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "email", "total_debt", "tenant", "is_active", "created_at")
    list_filter = ("is_active", "tenant", "created_at")
    search_fields = ("name", "phone", "email")
    readonly_fields = ("id", "total_debt", "created_at", "updated_at")
    fieldsets = (
        (
            _("Basic Information"),
            {
                "fields": ("tenant", "name", "phone", "email", "address"),
            },
        ),
        (
            _("Status & Financials"),
            {
                "fields": ("is_active", "total_debt"),
            },
        ),
        (
            _("Audit Log"),
            {
                "classes": ("collapse",),
                "fields": ("id", "created_at", "updated_at"),
            },
        ),
    )
