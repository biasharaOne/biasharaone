from django.contrib import admin
from .models.tenant import Tenant

@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ("name", "subdomain", "is_active", "created_at")
    search_fields = ("name", "subdomain")
    list_filter = ("is_active", "created_at")
    prepopulated_fields = {"subdomain": ("name",)}
    readonly_fields = ("id", "created_at", "updated_at", "deleted_at")
