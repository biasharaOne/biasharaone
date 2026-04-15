from datetime import timedelta
from unittest.mock import patch

import pytest
from django.utils import timezone

from apps.notifications.models import Notification
from apps.notifications.tasks import cleanup_old_notifications
from apps.notifications.tasks import send_email_notification
from apps.notifications.tests.factories import NotificationFactory
from apps.users.tests.factories import UserFactory

pytestmark = pytest.mark.django_db


class TestNotificationTasks:
    @patch("apps.notifications.tasks.send_mail")
    def test_send_email_notification(self, mock_send_mail):
        user = UserFactory()
        send_email_notification(user.id, "Test Title", "Test Body")
        mock_send_mail.assert_called_once()
        _args, kwargs = mock_send_mail.call_args
        assert kwargs["subject"] == "Test Title"
        assert kwargs["message"] == "Test Body"
        assert user.email in kwargs["recipient_list"]

    def test_cleanup_old_notifications(self):
        # Create an old notification
        old_notification = NotificationFactory()
        old_notification.created_at = timezone.now() - timedelta(days=10)
        old_notification.save(update_fields=["created_at"])

        # Create a new notification
        new_notification = NotificationFactory()

        assert Notification.objects.count() == 2

        result = cleanup_old_notifications()

        assert Notification.objects.count() == 1
        assert Notification.objects.first() == new_notification
        assert "Deleted 1 old notifications" in result
