from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.inventory.models.warehouse import Warehouse
from apps.tenants.api.serializers import TenantSerializer
from apps.users.models import User
from apps.users.models.choices import UserRole


class UserSerializer(serializers.ModelSerializer[User]):
    tenant = TenantSerializer(read_only=True)
    is_onboarded = serializers.SerializerMethodField()
    has_pin = serializers.SerializerMethodField()
    password = serializers.CharField(write_only=True, required=False)
    role = serializers.ChoiceField(choices=UserRole.choices, required=False)
    assigned_warehouses = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Warehouse.objects.none(),
        required=False,
    )

    def get_has_pin(self, obj: User) -> bool:
        return obj.has_pin

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and hasattr(request, "user") and getattr(request.user, "tenant", None):
            self.fields["assigned_warehouses"].child_relation.queryset = Warehouse.objects.filter(  # type: ignore[attr-defined]
                tenant=request.user.tenant,
            )

    class Meta:
        model = User
        fields = [
            "id",
            "name",
            "email",
            "username",
            "role",
            "phone_number",
            "is_active",
            "is_verified",
            "must_change_password",
            "tenant",
            "is_onboarded",
            "has_pin",
            "assigned_warehouses",
            "password",
            "url",
        ]

        extra_kwargs = {
            "url": {"view_name": "api:users:user-detail", "lookup_field": "pk"},
        }

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        instance = super().update(instance, validated_data)
        if password:
            instance.set_password(password)
            instance.save(update_fields=["password"])
        return instance

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        if instance.role:
            ret["role"] = instance.role.upper()
        else:
            ret["role"] = None

        ret["assigned_warehouses"] = [
            {"id": str(w.id), "name": w.name, "code": w.code} for w in instance.assigned_warehouses.all()
        ]
        return ret

    @extend_schema_field(bool)
    def get_is_onboarded(self, obj):
        """Forces is_onboarded to True during impersonation/support sessions."""
        request = self.context.get("request")
        if request and hasattr(request, "auth") and isinstance(request.auth, dict):
            if request.auth.get("is_impersonated"):
                return True
        return obj.is_onboarded


class UserDetailsSerializer(serializers.ModelSerializer):
    """
    Custom UserDetailsSerializer to handle our specific user fields.
    Replaces the default dj-rest-auth one which expects first_name/last_name.
    """

    tenant = TenantSerializer(read_only=True)
    role = serializers.SerializerMethodField()
    is_onboarded = serializers.SerializerMethodField()
    id = serializers.UUIDField(source="pk", read_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "name",
            "role",
            "phone_number",
            "is_verified",
            "must_change_password",
            "tenant",
            "is_onboarded",
        )
        read_only_fields = ("email", "role", "is_verified")

    @extend_schema_field(str)
    def get_role(self, obj):
        return obj.role.upper() if obj.role else None

    @extend_schema_field(bool)
    def get_is_onboarded(self, obj):
        """Forces is_onboarded to True during impersonation/support sessions."""
        request = self.context.get("request")
        # Handle cases where request.auth is a dict (SimpleJWT)
        if request and hasattr(request, "auth") and isinstance(request.auth, dict):
            if request.auth.get("is_impersonated"):
                return True
        return obj.is_onboarded
