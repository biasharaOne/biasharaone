from django.db.models.signals import pre_save
from django.dispatch import receiver

from apps.users.models.choices import UserRole
from apps.users.models.user import User


@receiver(pre_save, sender=User)
def sync_user_staff_status(sender, instance, **kwargs):
    """
    Automatically sets is_staff based on the user's role.
    Owners and Admins always have is_staff = True for administration access.
    """
    if instance.role in [UserRole.OWNER, UserRole.ADMIN]:
        instance.is_staff = True
    elif not instance.is_superuser:
        # Don't accidentally demote superusers
        instance.is_staff = False
