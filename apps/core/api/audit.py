from django.contrib.contenttypes.models import ContentType
from apps.core.models.audit import AuditLog

class AuditLogMixin:
    """
    Automated Audit Logging Mixin for ViewSets.
    Captured CREATE, UPDATE, and DELETE actions.
    """
    
    def perform_create(self, serializer):
        instance = serializer.save()
        self._log_audit(instance, AuditLog.Action.CREATE)

    def perform_update(self, serializer):
        # Fetch current state from DB before it's overwritten
        try:
            old_instance = self.get_queryset().get(pk=serializer.instance.pk)
            fields = serializer.validated_data.keys()
            old_values = {field: getattr(old_instance, field) for field in fields if hasattr(old_instance, field)}
        except Exception:
            old_values = {}
        
        instance = serializer.save()
        
        # Calculate changes
        change_set = {}
        for field, old_val in old_values.items():
            new_val = getattr(instance, field, None)
            if old_val != new_val:
                # Store as [old, new] strings for consistency
                change_set[field] = [
                    str(old_val) if old_val is not None else None,
                    str(new_val) if new_val is not None else None
                ]
        
        if change_set:
            self._log_audit(instance, AuditLog.Action.UPDATE, change_set)

    def perform_destroy(self, instance):
        self._log_audit(instance, AuditLog.Action.DELETE)
        instance.delete()

    def _log_audit(self, instance, action, change_set=None):
        try:
            request = self.request
            user = request.user if request.user.is_authenticated else None
            
            # Resolve Tenant: Try instance attribute first, then request context
            tenant_id = getattr(instance, "tenant_id", None)
            if not tenant_id:
                tenant_id = getattr(request, "tenant_id", None)
            
            if not tenant_id and user:
                tenant_id = getattr(user, "tenant_id", None)

            if not tenant_id:
                # Failsafe: Audit logs must be linked to a tenant
                return

            # Client metadata
            x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
            if x_forwarded_for:
                ip = x_forwarded_for.split(",")[0].strip()
            else:
                ip = request.META.get("REMOTE_ADDR")
                
            ua = request.META.get("HTTP_USER_AGENT", "")[:500]

            AuditLog.objects.create(
                tenant_id=tenant_id,
                user=user,
                action=action,
                content_type=ContentType.objects.get_for_model(instance),
                object_id=instance.pk,
                change_set=change_set or {},
                ip_address=ip,
                user_agent=ua
            )
        except Exception:
            # Audit logging failure should not block business operations
            pass
