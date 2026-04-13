from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.utils.translation import gettext_lazy as _
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from apps.notifications.models import Notification, NotificationPreference, Device


class NotificationHub:
    """
    Central service for triggering notifications across all channels.
    """

    @staticmethod
    def trigger(event_name, user, context=None, tenant=None):
        """
        Triggers a notification for a specific event.
        Logic:
        1. Determine title/body based on event and context.
        2. Check user preferences for this event type.
        3. Route to active channels.
        """
        # 1. Map event to standard title/body (this could be shifted to a template registry)
        title, body, msg_type = NotificationHub._get_content(event_name, context)
        
        # 2. Process In-App (Always create a DB record unless opted out)
        if NotificationHub._is_enabled(user, event_name, Notification.Channel.IN_APP):
            notification = Notification.objects.create(
                user=user,
                tenant=tenant,
                type=msg_type,
                channel=Notification.Channel.IN_APP,
                title=title,
                body=body,
                metadata=context or {}
            )
            # Broadcast via WebSockets
            NotificationHub._broadcast_realtime(user, notification)

        # 3. Process Email
        if NotificationHub._is_enabled(user, event_name, Notification.Channel.EMAIL):
            NotificationHub._send_email_async(user, title, body, event_name, context)

        # 4. Process Push (Mock for now, will call FCM task later)
        if NotificationHub._is_enabled(user, event_name, Notification.Channel.PUSH):
            NotificationHub._send_push_async(user, title, body, context)

    @staticmethod
    def _is_enabled(user, category, channel):
        """Check if a specific channel is enabled for a user/category."""
        pref = NotificationPreference.objects.filter(
            user=user, category=category, channel=channel
        ).first()
        if pref:
            return pref.is_enabled
        return True # Default to enabled

    @staticmethod
    def _broadcast_realtime(user, notification):
        """Broadcast live notification to the user's specific group."""
        channel_layer = get_channel_layer()
        if channel_layer:
            async_to_sync(channel_layer.group_send)(
                f"user_{user.id}",
                {
                    "type": "notification_message",
                    "id": str(notification.id),
                    "title": str(notification.title),
                    "body": str(notification.body),
                    "msg_type": notification.type,
                    "created_at": notification.created_at.isoformat(),
                }
            )

    @staticmethod
    def _get_content(event_name, context):
        """Helper to resolve templates/content for events."""
        if event_name == "sale_completed":
            amount = context.get("total_amount", "0.00")
            currency = context.get("currency", "USD")
            return (
                _("New Sale Completed"),
                _("A new sale of {}{!s} has been finalized.").format(currency, amount),
                Notification.NotificationType.SUCCESS
            )
        elif event_name == "low_stock":
            sku = context.get("sku", "Unknown")
            stock = context.get("stock", "0")
            return (
                _("Low Stock Alert"),
                _("Product {} is running low. Current stock: {}").format(sku, stock),
                Notification.NotificationType.WARNING
            )
        
        return (_("Notification"), _("You have a new update."), Notification.NotificationType.INFO)

    @staticmethod
    def _send_email_async(user, title, body, event_name, context):
        """Placeholder for async email sending via Celery."""
        from apps.notifications.tasks import send_email_notification
        send_email_notification.delay(user.id, title, body)

    @staticmethod
    def _send_push_async(user, title, body, context):
        """Placeholder for async Push Notification (FCM)."""
        from apps.notifications.tasks import send_push_notification
        send_push_notification.delay(user.id, title, body)
