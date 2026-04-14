from django.db import models
from django.utils.translation import gettext_lazy as _
from apps.core.models.base import BaseModel
from apps.core.utils import tenant_directory_path

class TenantBusinessProfile(BaseModel):
    """
    Business-specific details for a tenant used in legal documents like invoices.
    """
    tenant = models.OneToOneField(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="business_profile",
        verbose_name=_("Tenant")
    )
    
    address = models.TextField(_("Business Address"), blank=True)
    phone = models.CharField(_("Contact Phone"), max_length=20, blank=True)
    email = models.EmailField(_("Contact Email"), blank=True)
    
    tax_id = models.CharField(
        _("Tax ID / NIF"), 
        max_length=50, 
        blank=True,
        help_text=_("Numéro d'Identification Fiscale")
    )
    commerce_reg = models.CharField(
        _("Commerce Registry / RCCM"), 
        max_length=50, 
        blank=True,
        help_text=_("Registre du Commerce et du Crédit Mobilier")
    )
    
    logo = models.ImageField(
        _("Business Logo"), 
        upload_to=tenant_directory_path, 
        null=True, 
        blank=True
    )
    
    website = models.URLField(_("Website"), blank=True)

    class Meta:
        verbose_name = _("Tenant Business Profile")
        verbose_name_plural = _("Tenant Business Profiles")

    def __str__(self):
        return f"Profile for {self.tenant.name}"
