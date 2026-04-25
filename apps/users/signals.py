from django.db.models.signals import pre_save
from django.dispatch import receiver
from allauth.account.signals import email_confirmed

from apps.users.models.choices import UserRole
from apps.users.models.user import User


@receiver(pre_save, sender=User)
def sync_user_staff_status(sender, instance, **kwargs):
    """
    Ensures is_staff is ONLY True for superusers.
    - OWNER and ADMIN roles access the frontend admin dashboard (controlled by 'role', not is_staff).
    - is_staff=True grants Django /admin/ access, which is reserved exclusively for superusers.
    - All other roles (STAFF, CUSTOMER) are never staff.
    """
    if not instance.is_superuser:
        instance.is_staff = False


@receiver(email_confirmed)
def activate_user_on_email_confirmed(request, email_address, **kwargs):
    """
    Synchronizes the User status when their email is confirmed.
    Sets is_verified to True and ensures the account is_active.
    """
    user = email_address.user
    user.is_active = True
    user.is_verified = True
    user.save()
