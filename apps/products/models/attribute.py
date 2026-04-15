from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models.base import SoftDeleteModel


class Attribute(SoftDeleteModel):
    """
    Defines a type of variation (e.g., Color, Size, Material).
    """

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="attributes",
        verbose_name=_("Tenant"),
    )
    name = models.CharField(_("Name"), max_length=50)  # e.g., Color

    class Meta:
        verbose_name = _("Attribute")
        verbose_name_plural = _("Attributes")
        unique_together = ("tenant", "name")

    def __str__(self):
        return f"{self.name} ({self.tenant.name})"


class AttributeValue(SoftDeleteModel):
    """
    Specific value for an attribute (e.g., Red, XL, Cotton).
    """

    attribute = models.ForeignKey(
        Attribute,
        on_delete=models.CASCADE,
        related_name="values",
        verbose_name=_("Attribute"),
    )
    value = models.CharField(_("Value"), max_length=100)  # e.g., Red

    class Meta:
        verbose_name = _("Attribute Value")
        verbose_name_plural = _("Attribute Values")
        unique_together = ("attribute", "value")

    def __str__(self):
        return f"{self.attribute.name}: {self.value}"
