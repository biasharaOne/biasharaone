from django.db.models.signals import post_save
from django.dispatch import receiver

from .models.tenant import Tenant


@receiver(post_save, sender=Tenant)
def auto_enroll_tenant(sender, instance, created, **kwargs):
    """
    Automatically assign the 'Free' plan to any new tenant.
    """
    if created:
        from apps.billing.models import Subscription
        from apps.billing.models import SubscriptionPlan

        try:
            free_plan = SubscriptionPlan.objects.get(slug="free")
            Subscription.objects.get_or_create(
                tenant=instance,
                defaults={"plan": free_plan, "status": "ACTIVE"},
            )
        except SubscriptionPlan.DoesNotExist:
            # Plan not bootstrapped yet
            pass
