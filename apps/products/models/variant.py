from typing import TYPE_CHECKING

from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.managers.soft_delete import SoftDeleteManager
from apps.core.managers.soft_delete import SoftDeleteQuerySet
from apps.core.models.base import SoftDeleteModel

if TYPE_CHECKING:
    import uuid

    from django.db.models.manager import Manager

    from apps.inventory.models.adjustment import StockAdjustmentItem
    from apps.inventory.models.movement import StockMovement
    from apps.inventory.models.stock import Stock
    from apps.products.models.image import ProductImage
    from apps.sales.models.sale_item import SaleItem


class ProductVariantQuerySet(SoftDeleteQuerySet):
    def filter_by_tenant(self, tenant_id):
        return self.filter(product__tenant_id=tenant_id)


class ProductVariantManager(SoftDeleteManager):
    def get_queryset(self):
        return ProductVariantQuerySet(self.model, using=self._db).alive()

    def filter_by_tenant(self, tenant_id):
        return self.get_queryset().filter_by_tenant(tenant_id)


class ProductVariant(SoftDeleteModel):
    """
    The actual sellable SKU level item.
    Holds price, stock, and specific attributes.
    """

    if TYPE_CHECKING:
        product_id: uuid.UUID
        stocks: Manager[Stock]
        images: Manager[ProductImage]
        movements: Manager[StockMovement]
        adjustment_items: Manager[StockAdjustmentItem]
        sale_items: Manager[SaleItem]

    product = models.ForeignKey(
        "products.Product",
        on_delete=models.CASCADE,
        related_name="variants",
        verbose_name=_("Product Blueprint"),
    )
    sku = models.CharField(_("SKU"), max_length=100, db_index=True)
    barcode = models.CharField(_("Barcode"), max_length=100, blank=True, db_index=True)

    # Pricing
    price = models.DecimalField(_("Price"), max_digits=12, decimal_places=2)
    price_currency = models.CharField(
        _("Price Currency"),
        max_length=3,
        default="USD",
    )
    compare_at_price = models.DecimalField(
        _("Compare at Price"),
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text=_("Standard MSRP or strike-through price"),
    )
    cost_price = models.DecimalField(
        _("Cost Price"),
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )
    cost_price_currency = models.CharField(
        _("Cost Currency"),
        max_length=3,
        default="USD",
    )

    # Local Realities & Dimensions
    unit_of_measure = models.CharField(
        _("Unit of Measure"),
        max_length=50,
        default="Piece",
        help_text=_("e.g. Piece, Kg, Litro, Box"),
    )
    weight = models.DecimalField(_("Weight"), max_digits=8, decimal_places=2, null=True, blank=True)

    # Attribute Mapping
    attributes = models.JSONField(
        _("Attributes"),
        default=dict,
        blank=True,
        help_text=_("Dynamic JSON attributes e.g. {'color': 'red', 'size': 'XL'}"),
    )

    is_active = models.BooleanField(_("Is Active"), default=True)

    objects = ProductVariantManager()  # type: ignore[misc]
    all_objects = models.Manager()  # type: ignore[misc]

    class Meta:
        verbose_name = _("Product Variant")
        verbose_name_plural = _("Product Variants")
        indexes = [
            models.Index(fields=["sku"]),
            models.Index(fields=["barcode"]),
            models.Index(fields=["is_active"]),
        ]
        # SKU must be unique per tenant (Enforced via Product -> Tenant)
        # Note: True uniqueness is usually enforced by a custom clean() or manager
        # because the Tenant FK is on the Product, not the Variant.

    def __str__(self):
        attribute_summary = ", ".join([f"{k}: {v}" for k, v in self.attributes.items()]) if self.attributes else ""
        return f"{self.product.name} - {self.sku} ({attribute_summary})"

    def clean(self):
        from django.core.exceptions import ValidationError

        # Ensure SKU is unique within the tenant
        duplicate_sku = (
            ProductVariant.objects.filter(
                product__tenant=self.product.tenant,
                sku=self.sku,
            )
            .exclude(pk=self.pk)
            .exists()
        )

        if duplicate_sku:
            raise ValidationError({"sku": _("A variant with this SKU already exists in your company.")})
