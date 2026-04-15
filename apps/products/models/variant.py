from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.managers.soft_delete import SoftDeleteManager
from apps.core.managers.soft_delete import SoftDeleteQuerySet
from apps.core.models.base import SoftDeleteModel
from apps.payments.models import Currency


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
        choices=Currency.choices,
        default=Currency.USD,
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
        choices=Currency.choices,
        default=Currency.USD,
    )

    # Inventory
    stock_quantity = models.IntegerField(_("Stock Quantity"), default=0)
    low_stock_threshold = models.IntegerField(_("Low Stock Threshold"), default=5)

    # Local Realities & Dimensions
    unit_of_measure = models.CharField(
        _("Unit of Measure"),
        max_length=50,
        default="Piece",
        help_text=_("e.g. Piece, Kg, Litro, Box"),
    )
    weight = models.DecimalField(_("Weight"), max_digits=8, decimal_places=2, null=True, blank=True)

    # Attribute Mapping
    attributes = models.ManyToManyField(
        "products.AttributeValue",
        related_name="variants",
        verbose_name=_("Attribute Values"),
        blank=True,
    )

    is_active = models.BooleanField(_("Is Active"), default=True)

    objects = ProductVariantManager()
    all_objects = models.Manager()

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
        attribute_summary = ", ".join([str(val) for val in self.attributes.all()])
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
