from django.contrib import admin
from django.http import HttpResponseRedirect
from django.urls import path
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .models.profile import TenantBusinessProfile
from .models.tenant import Tenant

# Admin branding
admin.site.site_header = _("Biashara Commerce Platform")
admin.site.site_title = _("Biashara One Admin Portal")
admin.site.index_title = _("Platform Administration")


class TenantBusinessProfileInline(admin.StackedInline):
    """Show the business profile fields directly inside the Tenant admin page."""

    model = TenantBusinessProfile
    can_delete = False
    verbose_name_plural = _("Business Profile")
    extra = 0
    fieldsets = (
        (
            _("Legal & Contact"),
            {
                "fields": (
                    "address",
                    "phone",
                    "email",
                    "tax_id",
                    "commerce_reg",
                    "website",
                    "logo",
                ),
            },
        ),
    )


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "subdomain",
        "base_currency",
        "current_exchange_rate",
        "is_active",
        "is_deleted",
        "created_at",
        "row_actions",  # Inline buttons per row
    )
    list_filter = ("is_active", "base_currency", "is_deleted", "created_at")
    search_fields = ("name", "subdomain")
    prepopulated_fields = {"subdomain": ("name",)}
    readonly_fields = ("id", "created_at", "updated_at", "deleted_at", "storage_used_bytes")
    inlines = [TenantBusinessProfileInline]

    fieldsets = (
        (
            _("Company Identity"),
            {"fields": ("id", "name", "subdomain", "is_active")},
        ),
        (
            _("Financial Configuration"),
            {"fields": ("base_currency", "current_exchange_rate", "settings")},
        ),
        (
            _("Storage"),
            {"classes": ("collapse",), "fields": ("storage_used_bytes",)},
        ),
        (
            _("System Metadata"),
            {"classes": ("collapse",), "fields": ("created_at", "updated_at", "deleted_at")},
        ),
    )

    def get_queryset(self, request):
        """Show all tenants including soft-deleted ones."""
        return self.model.objects.with_deleted()

    # -----------------------------------------------------------------------
    # Inline row action buttons (visible in every table row)
    # -----------------------------------------------------------------------
    @admin.display(description=_("Actions"))
    def row_actions(self, obj):
        hard_delete_url = reverse("admin:tenants_tenant_hard_delete", args=[obj.pk])
        restore_url = reverse("admin:tenants_tenant_restore", args=[obj.pk])

        hard_delete_btn = format_html(
            '<a href="{}" style="background:#ba2121;color:white;padding:3px 8px;border-radius:4px;'
            'text-decoration:none;font-size:12px;margin-right:4px;" '
            "onclick=\"return confirm('Permanently delete this tenant? This cannot be undone.')\">"
            "🗑 Hard Delete</a>",
            hard_delete_url,
        )

        restore_btn = ""
        if obj.is_deleted:
            restore_btn = format_html(
                '<a href="{}" style="background:#28a745;color:white;padding:3px 8px;border-radius:4px;'
                'text-decoration:none;font-size:12px;">'
                "♻ Restore</a>",
                restore_url,
            )

        return format_html("{}{}", hard_delete_btn, restore_btn)

    # -----------------------------------------------------------------------
    # Custom URLs for row actions
    # -----------------------------------------------------------------------
    def get_urls(self):
        custom_urls = [
            path(
                "<pk>/hard-delete/",
                self.admin_site.admin_view(self.hard_delete_view),
                name="tenants_tenant_hard_delete",
            ),
            path(
                "<pk>/restore/",
                self.admin_site.admin_view(self.restore_view),
                name="tenants_tenant_restore",
            ),
        ]
        return custom_urls + super().get_urls()

    def hard_delete_view(self, request, pk):
        try:
            obj = self.model.objects.with_deleted().get(pk=pk)
            name = obj.name
            obj.hard_delete()
            self.message_user(request, _(f"✅ Tenant '{name}' permanently deleted."))
        except self.model.DoesNotExist:
            self.message_user(request, _("Tenant not found."), level="error")
        return HttpResponseRedirect(reverse("admin:tenants_tenant_changelist"))

    def restore_view(self, request, pk):
        try:
            obj = self.model.objects.with_deleted().get(pk=pk)
            obj.restore()
            self.message_user(request, _(f"✅ Tenant '{obj.name}' restored successfully."))
        except self.model.DoesNotExist:
            self.message_user(request, _("Tenant not found."), level="error")
        return HttpResponseRedirect(reverse("admin:tenants_tenant_changelist"))

    # -----------------------------------------------------------------------
    # Bulk dropdown actions
    # -----------------------------------------------------------------------
    actions = ["bulk_hard_delete", "bulk_restore"]

    @admin.action(description=_("⚠️ Hard delete selected tenants (permanent)"))
    def bulk_hard_delete(self, request, queryset):
        count, _ = queryset.hard_delete()
        self.message_user(request, _(f"✅ {count} tenant(s) permanently deleted."))

    @admin.action(description=_("♻️ Restore selected soft-deleted tenants"))
    def bulk_restore(self, request, queryset):
        count = queryset.update(is_deleted=False, deleted_at=None)
        self.message_user(request, _(f"✅ {count} tenant(s) restored."))


@admin.register(TenantBusinessProfile)
class TenantBusinessProfileAdmin(admin.ModelAdmin):
    list_display = ("tenant", "email", "phone", "tax_id", "commerce_reg", "website")
    search_fields = ("tenant__name", "email", "tax_id", "commerce_reg")
    readonly_fields = ("id", "created_at", "updated_at")

    fieldsets = (
        (_("Tenant"), {"fields": ("tenant",)}),
        (
            _("Legal & Contact"),
            {
                "fields": (
                    "address",
                    "phone",
                    "email",
                    "tax_id",
                    "commerce_reg",
                    "website",
                    "logo",
                ),
            },
        ),
        (
            _("System Metadata"),
            {"classes": ("collapse",), "fields": ("id", "created_at", "updated_at")},
        ),
    )
