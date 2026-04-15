from django.contrib import admin

from .models.subscription import Subscription
from .models.subscription import SubscriptionPlan


@admin.register(SubscriptionPlan)
class SubscriptionPlanAdmin(admin.ModelAdmin):
    list_display = ("name", "price_monthly", "max_products", "allow_images")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name", "slug")
    list_filter = ("allow_images",)


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("tenant", "plan", "status", "start_date", "current_period_end")
    list_filter = ("status", "plan", "start_date")
    search_fields = ("tenant__name", "plan__name")
    raw_id_fields = ("tenant",)
    date_hierarchy = "start_date"
