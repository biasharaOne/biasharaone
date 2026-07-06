from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models.base import BaseModel


class Allocation(BaseModel):
    """
    Temporarily locks a specific quantity of stock during a checkout process.
    """
    stock = models.ForeignKey(
        "inventory.Stock",
        on_delete=models.CASCADE,
        related_name="allocations",
        verbose_name=_("Stock"),
    )
    quantity_allocated = models.DecimalField(
        _("Allocated Quantity"),
        max_digits=12,
        decimal_places=3,
    )
    sale = models.ForeignKey(
        "sales.Sale",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="allocations",
        verbose_name=_("Sale"),
    )
    
    class Meta:
        verbose_name = _("Allocation")
        verbose_name_plural = _("Allocations")
        
    def __str__(self):
        return f"{self.quantity_allocated} allocated from {self.stock}"
