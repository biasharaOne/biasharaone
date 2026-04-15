from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class ProductsConfig(AppConfig):
    name = "apps.products"
    verbose_name = _("Product Catalog")

    def ready(self):
        import contextlib

        with contextlib.suppress(ImportError):
            import apps.products.signals  # noqa: F401
