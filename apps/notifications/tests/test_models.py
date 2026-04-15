import pytest

from apps.notifications.models import Notification
from apps.notifications.tests.factories import DeviceFactory
from apps.notifications.tests.factories import NotificationFactory
from apps.notifications.tests.factories import NotificationPreferenceFactory

pytestmark = pytest.mark.django_db


class TestNotificationModel:
    def test_notification_creation(self):
        notification = NotificationFactory()
        assert notification.id
        assert notification.type == Notification.NotificationType.INFO

    def test_mark_as_read(self):
        notification = NotificationFactory(read_at=None)
        assert not notification.read_at
        notification.mark_as_read()
        assert notification.read_at is not None


class TestNotificationPreferenceModel:
    def test_preference_creation(self):
        pref = NotificationPreferenceFactory()
        assert pref.id
        assert pref.is_enabled is True


class TestDeviceModel:
    def test_device_creation(self):
        device = DeviceFactory()
        assert device.id
        assert device.is_active is True
