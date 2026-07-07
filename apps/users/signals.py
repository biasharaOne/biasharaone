from allauth.account.signals import email_confirmed
from allauth.account.signals import password_changed
from django.contrib.auth.signals import user_logged_in
from django.contrib.auth.signals import user_logged_out
from django.contrib.auth.signals import user_login_failed
from django.db.models.signals import pre_save
from django.dispatch import receiver

from apps.core.models.audit import AuditLog
from apps.core.signals.audit import log_audit
from apps.users.models.user import User


@receiver(user_logged_in)
def audit_user_login(sender, request, user, **kwargs):
    """Logs successful user logins."""
    log_audit(user, AuditLog.Action.LOGIN)


@receiver(user_logged_out)
def audit_user_logout(sender, request, user, **kwargs):
    """Logs user logouts."""
    if user:
        log_audit(user, AuditLog.Action.LOGOUT)


@receiver(user_login_failed)
def audit_user_login_failed(sender, credentials, request, **kwargs):
    """Logs failed login attempts for security auditing."""
    email = credentials.get("email") or credentials.get("username")
    if email:
        user = User.objects.filter(email=email).first()
        if user:
            # Log against the targeted user if found
            log_audit(user, AuditLog.Action.LOGIN_FAILED, change_set={"attempt": [email, "FAILED"]})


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


@receiver(password_changed)
def clear_must_change_password(sender, request, user, **kwargs):
    """
    Automatically clears the must_change_password flag when a user
    successfully updates their password.
    """
    if user.must_change_password:
        user.must_change_password = False
        user.save()
        log_audit(
            user,
            AuditLog.Action.SYSTEM,
            change_set={"must_change_password": [True, False], "reason": "Password changed by user"},
        )
