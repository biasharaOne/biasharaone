from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class NotificationsConfig(AppConfig):
    name = "apps.notifications"
    verbose_name = _("Notifications")

    def ready(self):
        import contextlib

        with contextlib.suppress(ImportError):
            import apps.notifications.signals  # noqa: F401
