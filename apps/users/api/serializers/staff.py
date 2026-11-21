from django.contrib.auth import password_validation
from django.db import transaction
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from apps.users.models.choices import UserRole
from apps.users.models.user import User


class StaffCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating a new staff member (Manager or Cashier) within a tenant.
    Requires username and initial password. Automatically sets must_change_password=True.
    No PIN is required at creation; PINs are assigned/managed separately.
    """

    password = serializers.CharField(
        write_only=True,
        required=True,
        style={"input_type": "password"},
        help_text=_("Temporary password for the new staff member."),
    )
    role = serializers.ChoiceField(
        choices=[UserRole.STAFF_MANAGER, UserRole.STAFF_CASHIER],
        required=True,
        help_text=_("The operational role for the staff member."),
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
            "assigned_warehouses",
        )
        read_only_fields = ("id",)

    def validate_username(self, value):
        if not value:
            raise serializers.ValidationError(_("Username is required for staff members."))

        # Username must be unique across the platform
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError(_("This username is already taken."))
        return value

    def validate_password(self, value):
        password_validation.validate_password(value)
        return value

    @transaction.atomic
    def create(self, validated_data):
        # Extract fields that need special handling
        warehouses = validated_data.pop("assigned_warehouses", [])
        password = validated_data.pop("password")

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
        user.save()

        # Assign warehouses
        if warehouses:
            user.assigned_warehouses.set(warehouses)

        return user
