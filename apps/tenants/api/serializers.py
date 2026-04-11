from rest_framework import serializers
from ..models import Tenant, TenantBusinessProfile

class TenantBusinessProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TenantBusinessProfile
        fields = [
            "address", "phone", "email", "tax_id", 
            "commerce_reg", "logo", "website"
        ]

class TenantSerializer(serializers.ModelSerializer):
    business_profile = TenantBusinessProfileSerializer(read_only=True)
    
    class Meta:
        model = Tenant
        fields = ["id", "name", "subdomain", "is_active", "business_profile"]
        read_only_fields = ["id", "subdomain"]
