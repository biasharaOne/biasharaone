from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Customer, DebtRecord

class DebtRecordInline(admin.TabularInline):
    model = DebtRecord
    extra = 0
    readonly_fields = ("original_amount", "currency", "current_balance", "is_settled", "created_at")
    
    def has_add_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "email", "total_debt", "tenant", "is_active", "created_at")
    list_filter = ("is_active", "tenant", "created_at")
    search_fields = ("name", "phone", "email")
    readonly_fields = ("id", "total_debt", "created_at", "updated_at")
    inlines = [DebtRecordInline]
    
    fieldsets = (
        (_("Basic Information"), {
            "fields": ("tenant", "name", "phone", "email", "address")
        }),
        (_("Status & Financials"), {
            "fields": ("is_active", "total_debt")
        }),
        (_("Audit Log"), {
            "classes": ("collapse",),
            "fields": ("id", "created_at", "updated_at")
        }),
    )

@admin.register(DebtRecord)
class DebtRecordAdmin(admin.ModelAdmin):
    list_display = ("customer", "original_amount", "remaining_balance", "currency", "is_settled", "sale", "created_at")
    list_filter = ("is_settled", "currency", "tenant")
    search_fields = ("customer__name", "sale__reference")
    readonly_fields = ("id", "tenant", "customer", "sale", "original_amount", "currency", "created_at", "updated_at")
    
    def remaining_balance(self, obj):
        return obj.current_balance
    remaining_balance.short_description = _("Balance")

    def has_add_permission(self, request):
        return False # Debts are created via Sales or specific Credit workflow
    
    def has_delete_permission(self, request, obj=None):
        return False # Debt history must be preserved
