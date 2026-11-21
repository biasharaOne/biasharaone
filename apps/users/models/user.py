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
    Default custom user model for Biashara One Platform.
    Enforces tenant relationship for non-superusers and includes soft-delete support.
    """

    # First and last name do not cover name patterns around the globe
    name = models.CharField(_("Name of User"), blank=True, max_length=255)
    first_name = None  # type: ignore[assignment]
    last_name = None  # type: ignore[assignment]
    email = models.EmailField(_("email address"), db_index=True, unique=True, null=True, blank=True)  # type: ignore[assignment]
    username = models.CharField(
        _("Username"),
        max_length=150,
        unique=True,
        null=True,
        blank=True,
        help_text=_("Required for POS staff. Optional for owners using email."),
    )  # type: ignore[assignment]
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
        default=UserRole.TENANT_OWNER,
        help_text=_("The user's role within the tenant organization."),
    )
    assigned_warehouses = models.ManyToManyField(
        "inventory.Warehouse",
        blank=True,
        related_name="assigned_staff",
        verbose_name=_("Assigned Warehouses"),
        help_text=_("Warehouses this staff member is authorized to operate in."),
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
        help_text=_("Designates whether this user is an employee of the Biashara One Platform itself."),
    )
    pin = models.CharField(
        _("Cashier PIN"),
        max_length=128,
        blank=True,
        null=True,
        help_text=_("Hashed 4-6 digit numeric PIN for cashier POS terminal quick login."),
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    # Use SoftDeleteManager combined with DjangoUserManager
    objects: ClassVar[UserManager] = UserManager()
    all_objects = models.Manager()  # type: ignore[misc]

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
        return self.role == UserRole.TENANT_OWNER

    def is_staff_member(self) -> bool:
        """Returns True if the user is any type of operational staff (Manager or Cashier)."""
        return self.role in [UserRole.STAFF_MANAGER, UserRole.STAFF_CASHIER]

    def is_staff_manager(self) -> bool:
        return self.role == UserRole.STAFF_MANAGER

    def is_staff_cashier(self) -> bool:
        return self.role == UserRole.STAFF_CASHIER

    def is_admin(self) -> bool:
        # This is for the admin, they are staff member and can login on the backend admin too, for the system admin
        return self.role == UserRole.ADMIN

    def is_customer(self) -> bool:
        # This is for the customer, they can't login on the backend admin neither for the frontend admin, we will implement this leter
        return self.role == UserRole.CUSTOMER

    def is_system_admin(self) -> bool:
        """System Administrators are SuperUsers who manage the entire platform."""
        # This can login to the frontend and backend admin
        return self.is_superuser

    def set_pin(self, raw_pin: str) -> None:
        """
        Hashes and sets the cashier's 4-6 digit numeric PIN using Django's password hasher.
        """
        import re
        from django.contrib.auth.hashers import make_password
        from django.core.exceptions import ValidationError

        raw_str = str(raw_pin).strip()
        if not re.match(r"^\d{4,6}$", raw_str):
            raise ValidationError(_("PIN must be a 4 to 6 digit numeric code."))
        self.pin = make_password(raw_str)

    def check_pin(self, raw_pin: str) -> bool:
        """
        Verifies the raw numeric PIN against the stored hash.
        """
        from django.contrib.auth.hashers import check_password

        if not self.pin:
            return False
        return check_password(str(raw_pin).strip(), self.pin)

    @property
    def has_pin(self) -> bool:
        """
        Returns True if this user has an active cashier POS PIN configured.
        """
        return bool(self.pin)

    @property
    def is_onboarded(self) -> bool:
        """
        Determines if the user has completed the onboarding process.
        For Owners, this checks if their tenant has a completed business profile.
        Other roles are considered onboarded by default or follow different flows.
        """
        if self.is_superuser or self.role in [UserRole.ADMIN, UserRole.STAFF_MANAGER, UserRole.STAFF_CASHIER]:
            return True
        if self.role == UserRole.TENANT_OWNER and self.tenant:
            tenant = self.tenant
            profile = getattr(tenant, "business_profile", None)

            if not profile:
                return False

            # Address is strictly required
            if not profile.address:
                return False

            # At least one contact method is required
            if not profile.phone and not profile.email:
                return False

            # Check tenant-level onboarding fields
            return bool(tenant.base_currency)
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

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Active Invalidation: Clear permission cache if role/tenant or user attributes change
        if self.id:
            from apps.core.cache import PermissionCacheService

            PermissionCacheService.invalidate_user_permissions(self.id)

    def delete(self, using=None, keep_parents=False):  # noqa: FBT002
        """
        Soft delete the user. Appends a unique suffix to the username and email
        to free them up for future staff creation while maintaining the soft-delete record.
        """
        import uuid

        if self.username and not self.username.endswith("_deleted"):
            self.username = f"{self.username}_deleted_{uuid.uuid4().hex[:8]}"
        if self.email and not self.email.endswith("_deleted"):
            self.email = f"{self.email}_deleted_{uuid.uuid4().hex[:8]}"
        self.save(update_fields=["username", "email"])
        super().delete(using=using, keep_parents=keep_parents)

    def restore(self):
        """
        Restore a soft-deleted user. Removes the unique suffix from the username and email.
        """
        import re

        if self.username:
            self.username = re.sub(r"_deleted_[a-f0-9]+$", "", self.username)
        if self.email:
            self.email = re.sub(r"_deleted_[a-f0-9]+$", "", self.email)
        self.save(update_fields=["username", "email"])
        super().restore()
