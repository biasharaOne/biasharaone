from unittest.mock import patch

import pytest

from apps.notifications.models import Notification
from apps.notifications.models import NotificationPreference
from apps.notifications.services import NotificationHub
from apps.tenants.tests.factories import TenantFactory
from apps.users.tests.factories import UserFactory

pytestmark = pytest.mark.django_db


class TestNotificationHub:
    @patch("apps.notifications.services.NotificationHub._broadcast_realtime")
    @patch("apps.notifications.services.NotificationHub._send_email_async")
    @patch("apps.notifications.services.NotificationHub._send_push_async")
    def test_trigger_enabled_all_channels(self, mock_push, mock_email, mock_broadcast):
        user = UserFactory()
        tenant = TenantFactory()

        NotificationHub.trigger(
            event_name="sale_completed",
            user=user,
            tenant=tenant,
            context={"total_amount": "50.00", "currency": "USD"},
        )

        assert Notification.objects.count() == 1
        notification = Notification.objects.first()
        assert notification.user == user
        assert notification.channel == Notification.Channel.IN_APP

        mock_broadcast.assert_called_once_with(user, notification)
        mock_email.assert_called_once_with(
            user,
            "New Sale Completed",
            "A new sale of USD50.00 has been finalized.",
            "sale_completed",
            {"total_amount": "50.00", "currency": "USD"},
        )
        mock_push.assert_called_once()

    @patch("apps.notifications.services.NotificationHub._broadcast_realtime")
    @patch("apps.notifications.services.NotificationHub._send_email_async")
    @patch("apps.notifications.services.NotificationHub._send_push_async")
    def test_trigger_disabled_channels(self, mock_push, mock_email, mock_broadcast):
        user = UserFactory()
        tenant = TenantFactory()

        # Disable all channels for this user and event category
        for channel in ["IN_APP", "EMAIL", "PUSH"]:
            NotificationPreference.objects.create(
                user=user,
                category="sale_completed",
                channel=channel,
                is_enabled=False,
            )

        NotificationHub.trigger(
            event_name="sale_completed",
            user=user,
            tenant=tenant,
            context={},
        )

        assert Notification.objects.count() == 0
        mock_broadcast.assert_not_called()
        mock_email.assert_not_called()
        mock_push.assert_not_called()
