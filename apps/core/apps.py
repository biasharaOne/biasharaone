from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = "apps.core"
    verbose_name = "Core Infrastructure"

    def ready(self):
        import apps.core.signals.cache  # noqa
        import apps.core.signals.audit  # noqa
        import apps.core.signals.media  # noqa
