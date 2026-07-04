from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import UserManager as DjangoUserManager

from apps.core.managers.soft_delete import SoftDeleteManager


class UserManager(SoftDeleteManager, DjangoUserManager):
    """
    Custom manager for the User model.
    Inherits SoftDeleteManager capabilities while retaining Django's User creation logicals.
    """

    def _create_user(self, email: str | None, password: str | None, **extra_fields):
        """
        Create and save a user with the given email (or username) and password.
        """
        username = extra_fields.get("username")
        if not email and not username:
            raise ValueError("Either email or username must be set")
            
        if email:
            email = self.normalize_email(email)
            
        user = self.model(email=email, **extra_fields)
        user.password = make_password(password)  # type: ignore[attr-defined]
        user.save(using=self._db)
        return user

    def create_user(self, email: str | None = None, password: str | None = None, **extra_fields):  # type: ignore[override]
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email: str | None = None, password: str | None = None, **extra_fields):  # type: ignore[override]
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", "admin")
        extra_fields.setdefault("is_verified", True)
        extra_fields.setdefault("is_platform_employee", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        user = self._create_user(email, password, **extra_fields)
        
        try:
            from allauth.account.models import EmailAddress
            EmailAddress.objects.get_or_create(
                user=user,
                email=user.email,
                defaults={"verified": True, "primary": True}
            )
        except ImportError:
            pass
            
        return user
