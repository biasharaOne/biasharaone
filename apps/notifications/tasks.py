from celery import shared_task
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from datetime import timedelta

from apps.notifications.models import Notification


@shared_task
def send_email_notification(user_id, title, body):
    """
    Asynchronously sends an email notification to a user.
    """
    from apps.users.models import User
    try:
        user = User.objects.get(id=user_id)
        send_mail(
            subject=title,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
    except User.DoesNotExist:
        pass


@shared_task
def send_push_notification(user_id, title, body):
    """
    Placeholder for FCM Push delivery logic.
    """
    print(f"DEBUG: Triggering FCM Push for User {user_id}: {title}")
    # Integration with firebase-admin would go here


@shared_task
def cleanup_old_notifications():
    """
    Periodic task to delete notifications older than 7 days.
    """
    threshold = timezone.now() - timedelta(days=7)
    deleted_count, _ = Notification.objects.filter(
        created_at__lt=threshold
    ).delete()
    return f"Deleted {deleted_count} old notifications."
