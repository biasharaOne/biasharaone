from django.db import models
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _

from apps.core.managers.tenant import TenantManager
from apps.core.models.base import SoftDeleteModel


class Category(SoftDeleteModel):
    """
    Hierarchical category system for products.
    """

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="categories",
        verbose_name=_("Tenant"),
    )
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="children",
        verbose_name=_("Parent Category"),
    )
    name = models.CharField(_("Name"), max_length=100)
    slug = models.SlugField(_("Slug"), max_length=120)
    description = models.TextField(_("Description"), blank=True)

    # Metadata for local realities (e.g., sorting/display)
    ordering = models.PositiveIntegerField(_("Display Order"), default=0)
    is_active = models.BooleanField(_("Is Active"), default=True)

    objects = TenantManager()  # type: ignore[misc]
    all_objects = models.Manager()  # type: ignore[misc]

    class Meta:
        verbose_name = _("Category")
        verbose_name_plural = _("Categories")
        unique_together = ("tenant", "slug")
        ordering = ["ordering", "name"]
        indexes = [
            models.Index(fields=["tenant", "slug"]),
            models.Index(fields=["parent"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.tenant.name})"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
