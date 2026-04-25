from rest_framework import serializers

from apps.users.models import User
from apps.tenants.api.serializers import TenantSerializer


class UserSerializer(serializers.ModelSerializer[User]):
    tenant = TenantSerializer(read_only=True)
    role = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "name", "email", "role", "phone_number", "is_verified", "tenant", "is_onboarded", "url"]

        extra_kwargs = {
            "url": {"view_name": "api:users:user-detail", "lookup_field": "pk"},
        }

    def get_role(self, obj):
        return obj.role.upper() if obj.role else None


class UserDetailsSerializer(serializers.ModelSerializer):
    """
    Custom UserDetailsSerializer to handle our specific user fields.
    Replaces the default dj-rest-auth one which expects first_name/last_name.
    """
    tenant = TenantSerializer(read_only=True)
    role = serializers.SerializerMethodField()
    id = serializers.UUIDField(source="pk", read_only=True)

    class Meta:
        model = User
        fields = ("id", "email", "name", "role", "is_verified", "tenant", "is_onboarded")
        read_only_fields = ("email", "role", "is_verified", "is_onboarded")

    def get_role(self, obj):
        return obj.role.upper() if obj.role else None
