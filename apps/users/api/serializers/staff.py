import re

from django.contrib.auth import password_validation
from django.db import transaction
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from apps.inventory.models.warehouse import Warehouse
from apps.users.models.choices import UserRole
from apps.users.models.user import User


class StaffCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating a new staff member (Manager or Cashier) within a tenant.
    Requires full name, phone number, and initial password.
    Accepts an optional 4-digit numeric PIN at creation time for immediate POS use.
    If username is omitted, a unique username is automatically generated.
    """

    username = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
        help_text=_("Optional unique username. Auto-generated from name if omitted."),
    )
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={"input_type": "password"},
        help_text=_("Temporary password for the new staff member."),
    )
    pin = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=True,
        default="",
        style={"input_type": "password"},
        help_text=_("4-digit numeric PIN for cashier terminal operations."),
    )
    role = serializers.ChoiceField(
        choices=[UserRole.STAFF_MANAGER, UserRole.STAFF_CASHIER],
        required=False,
        default=UserRole.STAFF_CASHIER,
        help_text=_("The operational role for the staff member."),
    )
    assigned_warehouses = serializers.PrimaryKeyRelatedField(
        many=True,
        required=False,
        queryset=Warehouse.objects.none(),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and hasattr(request, "user") and getattr(request.user, "tenant", None):
            self.fields["assigned_warehouses"].queryset = Warehouse.objects.filter(
                tenant=request.user.tenant,
            )

    class Meta:
        model = User
        fields = (
            "id",
            "name",
            "username",
            "email",
            "phone_number",
            "role",
            "password",
            "pin",
            "assigned_warehouses",
        )
        read_only_fields = ("id",)

    def validate_username(self, value):
        cleaned = value.strip() if value else ""
        if cleaned:
            # Username must be unique across the platform
            if User.objects.filter(username=cleaned).exists():
                raise serializers.ValidationError(_("This username is already taken."))
        return cleaned

    def validate_pin(self, value):
        cleaned = str(value).strip() if value else ""
        if cleaned:
            if not re.match(r"^\d{4}$", cleaned):
                raise serializers.ValidationError(_("Cashier PIN must be exactly 4 numeric digits."))
        return cleaned

    def validate_password(self, value):
        password_validation.validate_password(value)
        return value

    @transaction.atomic
    def create(self, validated_data):
        # Extract fields that need special handling
        warehouses = validated_data.pop("assigned_warehouses", [])
        password = validated_data.pop("password")
        pin = validated_data.pop("pin", None)

        # Normalize optional email: empty string becomes None to preserve PostgreSQL null uniqueness
        email = validated_data.get("email")
        if not email or not str(email).strip():
            validated_data["email"] = None
        else:
            validated_data["email"] = str(email).strip().lower()

        # Auto-generate username if omitted
        username = validated_data.get("username", "").strip()
        if not username:
            name = validated_data.get("name", "").strip()
            phone = validated_data.get("phone_number", "").strip()
            base = re.sub(r"[^a-zA-Z0-9_]", "", name.lower().replace(" ", "_")) or (
                re.sub(r"[^0-9]", "", phone) if phone else "cashier"
            )
            candidate = base
            suffix = 1
            while User.objects.filter(username=candidate).exists():
                candidate = f"{base}_{suffix}"
                suffix += 1
            validated_data["username"] = candidate
        else:
            validated_data["username"] = username

        if warehouses:
            inactive_warehouses = [w.name for w in warehouses if not w.is_active]
            if inactive_warehouses:
                raise serializers.ValidationError(
                    {
                        "assigned_warehouses": _("Cannot assign staff to inactive warehouses: {}").format(
                            ", ".join(inactive_warehouses),
                        ),
                    },
                )

        # Extract the request to get the tenant of the owner creating this user
        request = self.context.get("request")
        if not request or not hasattr(request, "user") or not request.user.tenant:
            raise serializers.ValidationError(_("Cannot create staff outside a tenant context."))

        tenant = request.user.tenant

        # Create user
        user = User.objects.create(
            tenant=tenant,
            is_active=True,
            must_change_password=True,
            is_verified=True,  # Staff created by owners are verified by default
            **validated_data,
        )

        # Set password properly
        user.set_password(password)

        # Set PIN if provided
        if pin:
            user.set_pin(pin)

        user.save()

        # Assign warehouses if provided
        if warehouses:
            user.assigned_warehouses.set(warehouses)

        return user
