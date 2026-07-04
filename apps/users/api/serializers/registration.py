from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers

from apps.tenants.models.tenant import Tenant
from apps.users.models import User


class TenantRegistrationSerializer(serializers.Serializer):
    # User fields
    name = serializers.CharField(max_length=255)
    email_or_username = serializers.CharField(max_length=255)
    password = serializers.CharField(write_only=True)
    role = serializers.CharField(max_length=50, default="owner")

    def validate_role(self, value):
        if value.lower() != "owner":
            raise serializers.ValidationError("Only 'owner' role is allowed for new tenant registrations.")
        return value.lower()

    def validate(self, attrs):
        email_or_username = attrs.get('email_or_username', '')
        
        # Determine if it's an email or username
        is_email = '@' in email_or_username
        
        if is_email:
            if User.objects.filter(email=email_or_username).exists():
                raise serializers.ValidationError({"email_or_username": "A user with this email already exists."})
            attrs['email'] = email_or_username
            attrs['username'] = None
        else:
            if User.objects.filter(username=email_or_username).exists():
                raise serializers.ValidationError({"email_or_username": "This username is already taken."})
            attrs['email'] = None
            attrs['username'] = email_or_username
            
        validate_password(attrs['password'])
        return attrs

    def create(self, validated_data):
        from allauth.account.models import EmailAddress
        from django.utils.text import slugify
        import uuid

        with transaction.atomic():
            # Auto-generate temporary Tenant info
            base_slug = slugify(validated_data["name"]) or "business"
            unique_subdomain = f"{base_slug}-{uuid.uuid4().hex[:6]}"
            
            tenant = Tenant.objects.create(
                name=f"{validated_data['name']}'s Business",
                subdomain=unique_subdomain,
            )

            user = User.objects.create_user(
                email=validated_data["email"],
                username=validated_data["username"],
                password=validated_data["password"],
                name=validated_data["name"],
                role=validated_data["role"],
                tenant=tenant,
                is_active=True,  # They can login immediately, verification can be async/optional
            )

            # Create EmailAddress only if an email was provided
            if user.email:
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
