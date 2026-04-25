from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers

from apps.tenants.models.tenant import Tenant
from apps.users.models import User


class TenantRegistrationSerializer(serializers.Serializer):
    # Tenant fields
    company_name = serializers.CharField(max_length=255)
    subdomain = serializers.CharField(max_length=63)

    # User fields
    name = serializers.CharField(max_length=255)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    role = serializers.CharField(max_length=50)

    def validate_role(self, value):
        if value.lower() != "owner":
            raise serializers.ValidationError("Only 'owner' role is allowed for new tenant registrations.")
        return value.lower()

    def validate_subdomain(self, value):
        if Tenant.objects.filter(subdomain=value).exists():
            raise serializers.ValidationError("This subdomain is already taken.")
        return value

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        from allauth.account.models import EmailAddress

        with transaction.atomic():
            tenant = Tenant.objects.create(
                name=validated_data["company_name"],
                subdomain=validated_data["subdomain"],
            )

            user = User.objects.create_user(
                email=validated_data["email"],
                password=validated_data["password"],
                name=validated_data["name"],
                role=validated_data["role"],
                tenant=tenant,
                is_active=False,  # Required for mandatory verification
            )

            # Create EmailAddress and send confirmation
            EmailAddress.objects.create(
                user=user,
                email=user.email,
                primary=True,
                verified=False,
            ).send_confirmation(self.context.get("request"))

        return {
            "tenant": tenant,
            "user": user,
        }
