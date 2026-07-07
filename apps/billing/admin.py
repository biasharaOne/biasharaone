from django.contrib import admin

from .models.subscription import Subscription
from .models.subscription import SubscriptionChangeRequest
from .models.subscription import SubscriptionPayment
from .models.subscription import SubscriptionPlan


@admin.register(SubscriptionPlan)
class SubscriptionPlanAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "slug",
        "price_monthly",
        "price_yearly",
        "currency",
        "is_active",
        "is_public",
        "is_deleted",
    )
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name", "slug")
    list_filter = ("is_active", "is_public", "is_deleted", "currency")
    actions = ["restore_plans"]

    def get_queryset(self, request):
        """Include soft-deleted records in the admin view."""
        return SubscriptionPlan.all_objects.all()

    @admin.action(description="Restore selected plans")
    def restore_plans(self, request, queryset):
        """Restores soft-deleted plans."""
        updated = 0
        for obj in queryset:
            if obj.is_deleted:
                obj.restore()
                updated += 1
        self.message_user(request, f"Successfully restored {updated} plans.")


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("tenant", "plan", "status", "is_blocked", "start_date", "current_period_end")
    list_filter = ("status", "plan", "is_blocked", "start_date")
    search_fields = ("tenant__name", "plan__name")
    raw_id_fields = ("tenant",)
    date_hierarchy = "start_date"


@admin.register(SubscriptionChangeRequest)
class SubscriptionChangeRequestAdmin(admin.ModelAdmin):
    list_display = ("tenant", "plan", "status", "requested_by", "created_at")
    list_filter = ("status", "plan", "created_at")
    search_fields = ("tenant__name", "plan__name", "requested_by__email")
    raw_id_fields = ("tenant", "requested_by", "approved_by")


@admin.register(SubscriptionPayment)
class SubscriptionPaymentAdmin(admin.ModelAdmin):
    list_display = ("subscription", "amount", "currency", "method", "reference", "created_at")
    list_filter = ("method", "currency", "created_at")
    search_fields = ("subscription__tenant__name", "reference")
    raw_id_fields = ("subscription",)
