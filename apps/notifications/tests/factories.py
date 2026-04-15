import factory
from factory.django import DjangoModelFactory

from apps.notifications.models import Device
from apps.notifications.models import Notification
from apps.notifications.models import NotificationPreference
from apps.tenants.tests.factories import TenantFactory
from apps.users.tests.factories import UserFactory


class NotificationFactory(DjangoModelFactory):
    tenant = factory.SubFactory(TenantFactory)
    user = factory.SubFactory(UserFactory)
    title = factory.Faker("sentence", nb_words=4)
    body = factory.Faker("text")
    type = Notification.NotificationType.INFO
    channel = Notification.Channel.IN_APP

    class Meta:
        model = Notification


class NotificationPreferenceFactory(DjangoModelFactory):
    user = factory.SubFactory(UserFactory)
    category = "sale_completed"
    channel = Notification.Channel.IN_APP
    is_enabled = True

    class Meta:
        model = NotificationPreference


class DeviceFactory(DjangoModelFactory):
    user = factory.SubFactory(UserFactory)
    fcm_token = factory.Faker("uuid4")
    device_type = Device.DeviceType.WEB
    is_active = True

    class Meta:
        model = Device
