import uuid
from django.db import models
from django.utils import timezone
from datetime import timedelta

class ImpersonationToken(models.Model):
    """
    A short-lived, one-time use token that allows a System Admin 
    to log into a tenant's account via a magic link.
    """
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    
    admin_user = models.ForeignKey(
        'users.User', 
        on_delete=models.CASCADE, 
        related_name='created_impersonations'
    )
    target_user = models.ForeignKey(
        'users.User', 
        on_delete=models.CASCADE, 
        related_name='impersonation_entries'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.expires_at:
            # Tokens expire in 2 minutes by default for high security
            self.expires_at = timezone.now() + timedelta(minutes=2)
        super().save(*args, **kwargs)

    @property
    def is_valid(self):
        return self.used_at is None and self.expires_at > timezone.now()

    def mark_as_used(self):
        self.used_at = timezone.now()
        self.save()

    def __str__(self):
        return f"Impersonation: {self.admin_user.email} -> {self.target_user.email}"
