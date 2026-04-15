from rest_framework import serializers

from apps.users.models import User


class UserSerializer(serializers.ModelSerializer[User]):
    class Meta:
        model = User
        fields = ["id", "name", "email", "role", "phone_number", "is_verified", "tenant", "url"]

        extra_kwargs = {
            "url": {"view_name": "api:users:user-detail", "lookup_field": "pk"},
        }
