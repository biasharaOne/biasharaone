from rest_framework import serializers

from apps.users.models import User


class UserSerializer(serializers.ModelSerializer[User]):
    class Meta:
        model = User
        fields = ["id", "name", "email", "role", "phone_number", "is_verified", "tenant", "url"]

        extra_kwargs = {
            "url": {"view_name": "api:users:user-detail", "lookup_field": "pk"},
        }


class UserDetailsSerializer(serializers.ModelSerializer):
    """
    Custom UserDetailsSerializer to handle our specific user fields.
    Replaces the default dj-rest-auth one which expects first_name/last_name.
    """

    class Meta:
        model = User
        fields = ("pk", "email", "name", "role", "is_verified")
        read_only_fields = ("email", "role", "is_verified")
