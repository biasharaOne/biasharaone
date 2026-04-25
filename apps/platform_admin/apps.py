from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class PlatformAdminConfig(AppConfig):
    name = "apps.platform_admin"
    verbose_name = _("Platform Administration")

    def ready(self):
        pass
