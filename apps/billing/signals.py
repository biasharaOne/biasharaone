from django.db.models.signals import pre_save
from django.dispatch import receiver
from apps.products.models import Product, ProductImage
from apps.billing.services.quota_service import QuotaService

@receiver(pre_save, sender=Product)
def protect_product_quota(sender, instance, **kwargs):
    """
    Ensure the tenant doesn't exceed their product limit.
    Only checks on creation (instance.pk is None).
    """
    if instance._state.adding:
        QuotaService.check_product_quota(instance.tenant)

@receiver(pre_save, sender=ProductImage)
def protect_image_quota(sender, instance, **kwargs):
    """
    Ensure the tenant is allowed to have product images.
    """
    if instance._state.adding:
        # ProductImage usually links to Variant, and Variant to Product
        # I'll check how ProductImage is structured
        tenant = None
        if hasattr(instance, "variant") and instance.variant.product:
            tenant = instance.variant.product.tenant
        elif hasattr(instance, "product"):
            tenant = instance.product.tenant
            
        if tenant:
            QuotaService.check_image_quota(tenant)
