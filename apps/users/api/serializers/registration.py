from django.db import transaction
from django.contrib.auth.password_validation import validate_password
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
    position = serializers.CharField(max_length=150)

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
        with transaction.atomic():
            tenant = Tenant.objects.create(
                name=validated_data['company_name'],
                subdomain=validated_data['subdomain'],
            )
            
            user = User.objects.create_user(
                email=validated_data['email'],
                password=validated_data['password'],
                name=validated_data['name'],
                position=validated_data['position'],
                tenant=tenant,
                is_active=True
            )
        return {
            "tenant": tenant,
            "user": user
        }
