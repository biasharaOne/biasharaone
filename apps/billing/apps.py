from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class BillingConfig(AppConfig):
    name = "apps.billing"
    verbose_name = _("Billing & Subscriptions")

    def ready(self):
        import contextlib

        with contextlib.suppress(ImportError):
            import apps.billing.signals  # noqa: F401
