from django.db.models.signals import pre_save
from django.dispatch import receiver

from apps.billing.services.quota_service import QuotaService
from apps.products.models import Product
from apps.products.models import ProductImage


@receiver(pre_save, sender=Product)
def protect_product_quota(sender, instance, **kwargs):
    """
    Ensure the tenant doesn't exceed their product limit.
    Only checks on creation (instance.pk is None).
    """
    if instance._state.adding:  # noqa: SLF001
        QuotaService.check_product_quota(instance.tenant)


@receiver(pre_save, sender=ProductImage)
def protect_image_quota(sender, instance, **kwargs):
    """
    Ensure the tenant is allowed to have product images.
    """
    if instance._state.adding:  # noqa: SLF001
        tenant = None
        # Safely try to get tenant from related objects
        variant = getattr(instance, "variant", None)
        product = getattr(instance, "product", None)

        if variant and getattr(variant, "product", None):
            tenant = variant.product.tenant
        elif product:
            tenant = product.tenant

        if tenant:
            QuotaService.check_image_quota(tenant)
