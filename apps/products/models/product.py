from typing import TYPE_CHECKING

from django.db import models
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _

from apps.core.managers.tenant import TenantManager
from apps.core.models.base import SoftDeleteModel

if TYPE_CHECKING:
    import uuid

    from django.db.models.manager import Manager

    from apps.products.models.image import ProductImage
    from apps.products.models.variant import ProductVariant


class Product(SoftDeleteModel):
    """
    Blueprint model for a group of items (e.g., "Classic Cotton T-Shirt").
    Does not hold price or stock directly; those belong to Variants.
    """

    if TYPE_CHECKING:
        tenant_id: uuid.UUID
        category_id: uuid.UUID | None
        variants: Manager[ProductVariant]
        images: Manager[ProductImage]

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="products",
        verbose_name=_("Tenant"),
    )
    category = models.ForeignKey(
        "products.Category",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
        verbose_name=_("Category"),
    )
    name = models.CharField(_("Name"), max_length=255)
    slug = models.SlugField(_("Slug"), max_length=300)
    description = models.TextField(_("Description"), blank=True)

    # Optional Brand for local/formal categorization
    brand = models.CharField(_("Brand"), max_length=100, blank=True)

    is_active = models.BooleanField(_("Is Active"), default=True)

    objects = TenantManager()  # type: ignore[misc]
    all_objects = models.Manager()  # type: ignore[misc]

    class Meta:
        verbose_name = _("Product")
        verbose_name_plural = _("Products")
        unique_together = ("tenant", "slug")
        indexes = [
            models.Index(fields=["tenant", "slug"]),
            models.Index(fields=["category"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.tenant.name})"

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while True:
                qs = Product.all_objects.filter(tenant=self.tenant_id, slug=slug)
                if self.pk:
                    qs = qs.exclude(pk=self.pk)
                if not qs.exists():
                    break
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)
