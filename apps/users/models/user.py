from typing import ClassVar

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from apps.access.mixins import CapabilityMixin
from apps.core.models.base import SoftDeleteModel
from apps.users.managers.user import UserManager

from .choices import UserRole


class User(AbstractUser, SoftDeleteModel, CapabilityMixin):
    """
    Default custom user model for Boutika Platform.
    Enforces tenant relationship for non-superusers and includes soft-delete support.
    """

    # First and last name do not cover name patterns around the globe
    name = models.CharField(_("Name of User"), blank=True, max_length=255)
    first_name = None  # type: ignore[assignment]
    last_name = None  # type: ignore[assignment]
    email = models.EmailField(_("email address"), db_index=True, unique=True)
    username = None  # type: ignore[assignment]

    tenant = models.ForeignKey(
        "tenants.Tenant",
        related_name="users",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name=_("Tenant"),
    )
    role = models.CharField(
        _("Role"),
        max_length=50,
        choices=UserRole.choices,
        default=UserRole.STAFF,
        help_text=_("The user's role within the tenant organization."),
    )
    phone_number = models.CharField(
        _("Phone Number"),
        max_length=20,
        blank=True,
    )
    is_verified = models.BooleanField(
        _("Is Verified"),
        default=False,
        help_text=_("Designates whether this user has verified their account."),
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    # Use SoftDeleteManager combined with DjangoUserManager
    objects: ClassVar[UserManager] = UserManager()
    all_objects = models.Manager()

    class Meta(AbstractUser.Meta):
        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["tenant"]),
            models.Index(fields=["role"]),
        ]

    def __str__(self) -> str:
        return f"{self.email} ({self.role})"

    def is_owner(self) -> bool:
        return self.role == UserRole.OWNER

    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN

    def is_staff_member(self) -> bool:
        return self.role == UserRole.STAFF

    def is_customer(self) -> bool:
        return self.role == UserRole.CUSTOMER

    def is_system_admin(self) -> bool:
        """System Administrators are SuperUsers who manage the entire platform."""
        return self.is_superuser

    def get_absolute_url(self) -> str:
        """Get URL for user's detail view."""
        return reverse("users:detail", kwargs={"pk": self.id})

    def clean(self):
        super().clean()
        from django.core.exceptions import ValidationError

        if not self.is_superuser and not self.tenant:
            raise ValidationError(
                {
                    "tenant": _("A tenant is required for non-superusers."),
                },
            )
