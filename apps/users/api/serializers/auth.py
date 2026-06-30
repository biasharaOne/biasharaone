from allauth.account.forms import default_token_generator
from django.utils.http import urlsafe_base64_decode
from django.utils.encoding import force_str
from rest_framework import serializers
from dj_rest_auth.serializers import PasswordResetConfirmSerializer
from apps.users.models import User
import uuid
from dj_rest_auth.serializers import JWTSerializer as DefaultJWTSerializer
from .user import UserDetailsSerializer

class CustomJWTSerializer(DefaultJWTSerializer):
    user = UserDetailsSerializer()

class CustomPasswordResetConfirmSerializer(PasswordResetConfirmSerializer):
    """
    Custom serializer to handle both Base64 and Hexadecimal UIDs.
    This fixes the mismatch between Allauth (Hex) and Dj-Rest-Auth (Base64).
    """
    
    def validate(self, attrs):
        uid = attrs.get('uid')
        token = attrs.get('token')
        
        # Try decoding as Hex first (Allauth default for UUIDs)
        try:
            user_id = uuid.UUID(uid)
            self.user = User.objects.get(pk=user_id)
        except (ValueError, User.DoesNotExist, TypeError):
            # Fallback to Base64 (Standard Django/Dj-Rest-Auth)
            try:
                uid_decoded = force_str(urlsafe_base64_decode(uid))
                self.user = User.objects.get(pk=uid_decoded)
            except (TypeError, ValueError, OverflowError, User.DoesNotExist):
                raise serializers.ValidationError({'uid': ['Invalid value.']})

        # Validate the token against the found user
        if not default_token_generator.check_token(self.user, token):
            raise serializers.ValidationError({'token': ['Invalid value.']})

        # Construct SetPasswordForm instance as required by parent class save() method
        self.set_password_form = self.set_password_form_class(
            user=self.user, data=attrs,
        )
        if not self.set_password_form.is_valid():
            raise serializers.ValidationError(self.set_password_form.errors)

        return attrs

    def save(self):
        """
        After the password is saved, we clear the security flag.
        """
        user = super().save()
        if user.must_change_password:
            user.must_change_password = False
            user.save(update_fields=['must_change_password'])
            
            from apps.core.signals.audit import log_audit
            from apps.core.models.audit import AuditLog
            log_audit(
                user, 
                AuditLog.Action.SYSTEM, 
                change_set={"must_change_password": [True, False], "reason": "Password reset completed via API"}
            )
        return user
