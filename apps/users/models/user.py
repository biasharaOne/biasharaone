from typing import ClassVar

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from apps.core.models.base import SoftDeleteModel
from apps.users.managers.user import UserManager


class User(AbstractUser, SoftDeleteModel):
    """
    Default custom user model for Boutika Platform.
    Enforces tenant relationship for non-superusers and includes soft-delete support.
    """

    # First and last name do not cover name patterns around the globe
    name = models.CharField(_("Name of User"), blank=True, max_length=255)
    first_name = None  # type: ignore[assignment]
    last_name = None  # type: ignore[assignment]
    email = models.EmailField(_("email address"), unique=True)
    username = None  # type: ignore[assignment]
    
    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name=_("Tenant")
    )
    position = models.CharField(
        _("Position / Role"), 
        max_length=150, 
        blank=True,
        help_text=_("The user's role or position within the tenant organization.")
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    # Use SoftDeleteManager combined with DjangoUserManager
    objects: ClassVar[UserManager] = UserManager()

    def get_absolute_url(self) -> str:
        """Get URL for user's detail view."""
        return reverse("users:detail", kwargs={"pk": self.id})

    def clean(self):
        super().clean()
        from django.core.exceptions import ValidationError
        if not self.is_superuser and not self.tenant:
            raise ValidationError({
                "tenant": _("A tenant is required for non-superusers.")
            })
