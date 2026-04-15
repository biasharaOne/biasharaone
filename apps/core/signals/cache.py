from django.db.models.signals import post_delete
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.core.cache import BoutikaCacheService
from apps.products.models.category import Category
from apps.products.models.product import Product
from apps.products.models.variant import ProductVariant
from apps.tenants.models.profile import TenantBusinessProfile


@receiver([post_save, post_delete], sender=Product)
def invalidate_product_cache(sender, instance, **kwargs):
    """Clear product-related API cache when a product is modified."""
    BoutikaCacheService.clear_tenant_cache(instance.tenant_id, "api")


@receiver([post_save, post_delete], sender=ProductVariant)
def invalidate_variant_cache(sender, instance, **kwargs):
    """Clear product-related API cache when a variant is modified."""
    # variants are linked to products, which are linked to tenants
    BoutikaCacheService.clear_tenant_cache(instance.product.tenant_id, "api")


@receiver([post_save, post_delete], sender=Category)
def invalidate_category_cache(sender, instance, **kwargs):
    """Clear category-related API cache when a category is modified."""
    BoutikaCacheService.clear_tenant_cache(instance.tenant_id, "api")


@receiver([post_save, post_delete], sender=TenantBusinessProfile)
def invalidate_profile_cache(sender, instance, **kwargs):
    """Clear tenant profile API cache when business profile details change."""
    BoutikaCacheService.clear_tenant_cache(instance.tenant_id, "api")
