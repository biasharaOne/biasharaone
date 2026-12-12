from allauth.account.decorators import secure_admin_login
from django.conf import settings
from django.contrib import admin
from django.contrib.auth import admin as auth_admin
from django.http import HttpResponseRedirect
from django.urls import path
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .forms import UserAdminChangeForm
from .forms import UserAdminCreationForm
from .models import User

if settings.DJANGO_ADMIN_FORCE_ALLAUTH:
    admin.autodiscover()
    admin.site.login = secure_admin_login(admin.site.login)  # type: ignore[method-assign]


@admin.register(User)
class UserAdmin(auth_admin.UserAdmin):
    form = UserAdminChangeForm
    add_form = UserAdminCreationForm

    readonly_fields = [
        "id",
        "last_login",
        "date_joined",
        "created_at",
        "updated_at",
        "deleted_at",
        "is_deleted",
    ]

    fieldsets = (
        (
            _("Identity"),
            {
                "fields": ("id", "email", "password"),
            },
        ),
        (
            _("Personal Info"),
            {
                "fields": ("name", "phone_number"),
            },
        ),
        (
            _("Role & Tenant"),
            {
                "fields": ("role", "tenant"),
            },
        ),
        (
            _("Account Status"),
            {
                "fields": (
                    "is_active",
                    "is_verified",
                    "is_staff",
                    "is_superuser",
                ),
            },
        ),
        (
            _("Permissions"),
            {
                "classes": ("collapse",),
                "fields": ("groups", "user_permissions"),
            },
        ),
        (
            _("Soft Delete"),
            {
                "classes": ("collapse",),
                "fields": ("is_deleted", "deleted_at"),
            },
        ),
        (
            _("Timestamps"),
            {
                "classes": ("collapse",),
                "fields": ("last_login", "date_joined", "created_at", "updated_at"),
            },
        ),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "name", "role", "tenant", "password1", "password2"),
            },
        ),
    )

    list_display = [
        "email",
        "name",
        "role",
        "tenant",
        "is_active",
        "is_verified",
        "is_staff",
        "is_superuser",
        "is_deleted",
        "date_joined",
        "row_actions",  # Inline buttons per row
    ]
    list_filter = [
        "role",
        "is_active",
        "is_verified",
        "is_staff",
        "is_superuser",
        "is_deleted",
        "tenant",
    ]
    search_fields = ["name", "email", "tenant__name"]
    ordering = ["-date_joined"]

    def get_queryset(self, request):
        """Show all users including soft-deleted ones."""
        return self.model.objects.with_deleted()

    # -----------------------------------------------------------------------
    # Inline row action buttons
    # -----------------------------------------------------------------------
    @admin.display(description=_("Actions"))
    def row_actions(self, obj):
        hard_delete_url = reverse("admin:users_user_hard_delete", args=[obj.pk])
        restore_url = reverse("admin:users_user_restore", args=[obj.pk])

        hard_delete_btn = format_html(
            '<a href="{}" style="background:#ba2121;color:white;padding:3px 8px;border-radius:4px;'
            'text-decoration:none;font-size:12px;margin-right:4px;" '
            "onclick=\"return confirm('Permanently delete this user? This cannot be undone.')\">"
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
                name="users_user_hard_delete",
            ),
            path(
                "<pk>/restore/",
                self.admin_site.admin_view(self.restore_view),
                name="users_user_restore",
            ),
        ]
        return custom_urls + super().get_urls()

    def hard_delete_view(self, request, pk):
        try:
            obj = self.model.objects.with_deleted().get(pk=pk)
            email = obj.email
            obj.hard_delete()
            self.message_user(request, _(f"✅ User '{email}' permanently deleted."))
        except self.model.DoesNotExist:
            self.message_user(request, _("User not found."), level="error")
        return HttpResponseRedirect(reverse("admin:users_user_changelist"))

    def restore_view(self, request, pk):
        try:
            obj = self.model.objects.with_deleted().get(pk=pk)
            obj.restore()
            self.message_user(request, _(f"✅ User '{obj.email}' restored successfully."))
        except self.model.DoesNotExist:
            self.message_user(request, _("User not found."), level="error")
        return HttpResponseRedirect(reverse("admin:users_user_changelist"))

    # -----------------------------------------------------------------------
    # Bulk dropdown actions (list view: select all → Action dropdown → Go)
    # -----------------------------------------------------------------------
    actions = ["bulk_hard_delete", "bulk_restore", "bulk_activate", "bulk_deactivate"]

    @admin.action(description=_("⚠️ Hard delete selected users (permanent)"))
    def bulk_hard_delete(self, request, queryset):
        count, _ = queryset.hard_delete()
        self.message_user(request, _(f"✅ {count} user(s) permanently deleted."))

    @admin.action(description=_("♻️ Restore selected soft-deleted users"))
    def bulk_restore(self, request, queryset):
        count = queryset.update(is_deleted=False, deleted_at=None)
        self.message_user(request, _(f"✅ {count} user(s) restored."))

    @admin.action(description=_("✅ Activate selected users"))
    def bulk_activate(self, request, queryset):
        count = queryset.update(is_active=True)
        self.message_user(request, _(f"✅ {count} user(s) activated."))

    @admin.action(description=_("🚫 Deactivate selected users"))
    def bulk_deactivate(self, request, queryset):
        count = queryset.update(is_active=False)
        self.message_user(request, _(f"🚫 {count} user(s) deactivated."))


from .models import ImpersonationToken


@admin.register(ImpersonationToken)
class ImpersonationTokenAdmin(admin.ModelAdmin):
    pass
