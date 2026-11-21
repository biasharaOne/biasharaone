import re
from django.db.models import Q
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from apps.users.models import User
from apps.users.models.choices import UserRole


class CashierPinLoginSerializer(serializers.Serializer):
    """
    Serializer for rapid offline or online cashier authentication via numeric PIN or password.
    Supports login via username, email, or phone number.
    """

    identifier = serializers.CharField(
        required=True,
        help_text=_("Cashier username, email address, or phone number."),
    )
    pin = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
        write_only=True,
        style={"input_type": "password"},
        help_text=_("4-digit numeric cashier PIN."),
    )
    password = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
        write_only=True,
        style={"input_type": "password"},
        help_text=_("Account password (for cashiers without an initialized PIN or initial setup)."),
    )

    def validate(self, attrs):
        identifier = attrs.get("identifier", "").strip()
        pin = attrs.get("pin", "").strip() if attrs.get("pin") else ""
        password = attrs.get("password", "")

        if not pin and not password:
            raise serializers.ValidationError(
                {"detail": _("Please provide your 4-digit PIN or account password to log in.")}
            )

        # Find user across allowed identifier fields (username, name, email, or phone)
        try:
            user = User.objects.get(
                Q(username__iexact=identifier)
                | Q(name__iexact=identifier)
                | Q(email__iexact=identifier)
                | Q(phone_number=identifier)
            )
        except User.DoesNotExist:
            raise serializers.ValidationError(
                {"detail": _("Invalid credentials or cashier not found.")}
            )
        except User.MultipleObjectsReturned:
            # Fall back to exact username or name match if duplicates exist across fields
            user = User.objects.filter(Q(username__iexact=identifier) | Q(name__iexact=identifier)).first()
            if not user:
                raise serializers.ValidationError(
                    {"detail": _("Multiple matching users found. Please use your exact username.")}
                )

        if not user.is_active:
            raise serializers.ValidationError({"detail": _("This user account is inactive.")})

        # Cashier login is restricted to staff roles and tenant owners
        allowed_roles = [
            UserRole.STAFF_CASHIER,
            UserRole.STAFF_MANAGER,
            UserRole.TENANT_OWNER,
            UserRole.ADMIN,
        ]
        if user.role not in allowed_roles and not user.is_superuser:
            raise serializers.ValidationError(
                {"detail": _("Access denied. Cashier login is only allowed for operational staff.")}
            )

        # Authentication check
        authenticated = False

        # 1. Check password if password provided
        if password and user.check_password(password):
            authenticated = True
        # 2. Check PIN if pin provided
        elif pin:
            if user.pin and user.check_pin(pin):
                authenticated = True
            elif user.check_password(pin):
                # User typed password in the credential box
                authenticated = True
            elif not user.pin:
                raise serializers.ValidationError(
                    {"detail": _("No PIN is configured for this account. Please sign in with your password.")}
                )
            else:
                raise serializers.ValidationError({"detail": _("Invalid PIN provided.")})
        else:
            raise serializers.ValidationError({"detail": _("Invalid password provided.")})

        if not authenticated:
            raise serializers.ValidationError({"detail": _("Invalid credentials provided.")})

        attrs["user"] = user
        return attrs


class SetCashierPinSerializer(serializers.Serializer):
    """
    Serializer to set or change a cashier's 4-6 digit numeric PIN.
    """

    pin = serializers.CharField(
        required=True,
        write_only=True,
        style={"input_type": "password"},
        help_text=_("New 4 to 6 digit numeric PIN."),
    )
    pin_confirm = serializers.CharField(
        required=True,
        write_only=True,
        style={"input_type": "password"},
        help_text=_("Confirmation of the new PIN."),
    )

    def validate(self, attrs):
        pin = str(attrs.get("pin", "")).strip()
        pin_confirm = str(attrs.get("pin_confirm", "")).strip()

        if not re.match(r"^\d{4,6}$", pin):
            raise serializers.ValidationError({"pin": _("PIN must be a 4 to 6 digit numeric code.")})

        if pin != pin_confirm:
            raise serializers.ValidationError({"pin_confirm": _("PIN confirmation does not match.")})

        attrs["cleaned_pin"] = pin
        return attrs

    def save(self, user: User) -> User:
        user.set_pin(self.validated_data["cleaned_pin"])
        user.save(update_fields=["pin"])
        return user
