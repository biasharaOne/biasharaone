from django.db.models.signals import post_delete
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.billing.models.subscription import SubscriptionPlan
from apps.core.cache import BiasharaCacheService
from apps.customers.models import Customer
from apps.inventory.models import Stock
from apps.inventory.models import Warehouse
from apps.payments.models import ExchangeRateLog
from apps.products.models.category import Category
from apps.products.models.product import Product
from apps.products.models.variant import ProductVariant
from apps.tenants.models.profile import TenantBusinessProfile


@receiver([post_save, post_delete], sender=Product)
def invalidate_product_cache(sender, instance, **kwargs):
    """Clear product-related API cache when a product is modified."""
    BiasharaCacheService.clear_tenant_cache(instance.tenant_id, "api")


@receiver([post_save, post_delete], sender=ProductVariant)
def invalidate_variant_cache(sender, instance, **kwargs):
    """Clear product-related API cache when a variant is modified."""
    # variants are linked to products, which are linked to tenants
    BiasharaCacheService.clear_tenant_cache(instance.product.tenant_id, "api")


@receiver([post_save, post_delete], sender=Category)
def invalidate_category_cache(sender, instance, **kwargs):
    """Clear category-related API cache when a category is modified."""
    BiasharaCacheService.clear_tenant_cache(instance.tenant_id, "api")


@receiver([post_save, post_delete], sender=TenantBusinessProfile)
def invalidate_profile_cache(sender, instance, **kwargs):
    """Clear tenant profile API cache when business profile details change."""
    BiasharaCacheService.clear_tenant_cache(instance.tenant_id, "api")


@receiver([post_save, post_delete], sender=Warehouse)
def invalidate_warehouse_cache(sender, instance, **kwargs):
    """Clear API cache when a warehouse is modified."""
    BiasharaCacheService.clear_tenant_cache(instance.tenant_id, "api")


@receiver([post_save, post_delete], sender=Stock)
def invalidate_stock_cache(sender, instance, **kwargs):
    """Clear API cache when stock is modified."""
    BiasharaCacheService.clear_tenant_cache(instance.warehouse.tenant_id, "api")


@receiver([post_save, post_delete], sender=Customer)
def invalidate_customer_cache(sender, instance, **kwargs):
    """Clear API cache when a customer is modified."""
    BiasharaCacheService.clear_tenant_cache(instance.tenant_id, "api")


@receiver([post_save, post_delete], sender=SubscriptionPlan)
def invalidate_subscription_plan_cache(sender, instance, **kwargs):
    """Clear API cache when a subscription plan is modified."""
    BiasharaCacheService.clear_tenant_cache("global", "api")


@receiver([post_save, post_delete], sender=ExchangeRateLog)
def invalidate_exchange_rate_cache(sender, instance, **kwargs):
    """Clear API cache when an exchange rate is updated."""
    BiasharaCacheService.clear_tenant_cache(instance.tenant_id, "api")
