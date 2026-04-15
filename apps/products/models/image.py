from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models.base import SoftDeleteModel
from apps.core.utils import tenant_directory_path


class ProductImage(SoftDeleteModel):
    """
    Multiple images per product.
    Can be assigned to a product blueprint or a specific variant.
    """

    product = models.ForeignKey(
        "products.Product",
        on_delete=models.CASCADE,
        related_name="images",
        verbose_name=_("Product"),
    )
    variant = models.ForeignKey(
        "products.ProductVariant",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="images",
        verbose_name=_("Variant"),
    )

    # Cloudinary-ready ImageField.
    # DEFAULT_FILE_STORAGE in settings controls where this goes.
    image = models.ImageField(
        _("Image"),
        upload_to=tenant_directory_path,
        blank=True,
        null=True,
    )

    alt_text = models.CharField(_("Alt Text"), max_length=255, blank=True)
    is_feature = models.BooleanField(_("Is Feature Image"), default=False)
    order = models.PositiveIntegerField(_("Order"), default=0)

    class Meta:
        verbose_name = _("Product Image")
        verbose_name_plural = _("Product Images")
        ordering = ["order"]

    def __str__(self):
        return f"Image for {self.product.name}"

    @property
    def image_url(self) -> str:
        """
        Placeholder logic fallback.
        """
        if self.image and hasattr(self.image, "url"):
            return self.image.url
        return "https://via.placeholder.com/600x600.png?text=No+Image+Available"
