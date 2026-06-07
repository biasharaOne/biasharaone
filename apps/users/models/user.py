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
    must_change_password = models.BooleanField(
        _("Must Change Password"),
        default=False,
        help_text=_("If enabled, the user will be forced to change their password on next login."),
    )
    is_platform_employee = models.BooleanField(
        _("Is Platform Employee"),
        default=False,
        help_text=_("Designates whether this user is an employee of the Boutika Platform itself."),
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
        # This is only for the owner of the tenant, not for the system admin
        return self.role == UserRole.OWNER

    def is_admin(self) -> bool:
        # This is for the admin, they are staff member and can login on the backend admin too, for the system admin
        return self.role == UserRole.ADMIN

    def is_staff_member(self) -> bool:
        # This is only for the staff of the tenant, not for the system admin
        return self.role == UserRole.STAFF

    def is_customer(self) -> bool:
        # This is for the customer, they can't login on the backend admin neither for the frontend admin, we will implement this leter
        return self.role == UserRole.CUSTOMER

    def is_system_admin(self) -> bool:
        """System Administrators are SuperUsers who manage the entire platform."""
        # This can login to the frontend and backend admin
        return self.is_superuser

    @property
    def is_onboarded(self) -> bool:
        """
        Determines if the user has completed the onboarding process.
        For Owners, this checks if their tenant has a completed business profile.
        Other roles are considered onboarded by default or follow different flows.
        """
        if self.is_superuser or self.role in [UserRole.ADMIN, UserRole.STAFF]:
            return True
        if self.role == UserRole.OWNER and self.tenant:
            tenant = self.tenant
            profile = getattr(tenant, "business_profile", None)
            
            if not profile:
                return False
                
            # Strict check: All business profile fields must be filled
            # We exclude 'logo' if you want it to be optional, but for now we follow "all entries"
            required_profile_fields = [
                profile.address,
                profile.phone,
                profile.email,
                profile.tax_id,
                profile.commerce_reg,
                # profile.website, # Optional? Let's keep it strict if you want
            ]
            
            # Check tenant-level onboarding fields
            if not tenant.base_currency or not tenant.current_exchange_rate:
                return False
                
            return all(required_profile_fields)
        return False

    def get_absolute_url(self) -> str:
        """Get URL for user's detail view in the admin."""
        return reverse("admin:users_user_change", kwargs={"object_id": self.id})

    def clean(self):
        super().clean()
        from django.core.exceptions import ValidationError

        if not self.is_superuser and not self.is_platform_employee and not self.tenant:
            raise ValidationError(
                {
                    "tenant": _("A tenant is required for non-platform employees."),
                },
            )
