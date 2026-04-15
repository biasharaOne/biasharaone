from django.apps import AppConfig


class TenantsConfig(AppConfig):
    name = "apps.tenants"
    verbose_name = "Tenants"

    def ready(self):
        import contextlib

        with contextlib.suppress(ImportError):
            import apps.tenants.signals  # noqa: F401
