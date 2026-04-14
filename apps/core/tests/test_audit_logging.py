from django.test import TransactionTestCase, RequestFactory
from django.contrib.auth import get_user_model
from apps.tenants.models import Tenant
from apps.products.models import Category
from apps.core.models.audit import AuditLog
from apps.core.context import set_audit_context
from apps.core.middleware.audit import AuditMiddleware
import uuid

User = get_user_model()

class AuditLoggingTestCase(TransactionTestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.tenant = Tenant.objects.create(name="Test Tenant", subdomain="test")
        self.user = User.objects.create_user(
            email="test@example.com", 
            password="password",
            tenant=self.tenant,
            name="Test User"
        )
        # Clear any audit logs created during setup
        AuditLog.objects.all().delete()

    def test_audit_create(self):
        """Test that creating a model instance generates a CREATE audit log."""
        with self.settings(CELERY_TASK_ALWAYS_EAGER=True):
            set_audit_context(user=self.user, ip_address="127.0.0.1", user_agent="TestAgent")
            category = Category.objects.create(
                tenant=self.tenant,
                name="New Category"
            )
            
        log = AuditLog.objects.filter(object_id=category.pk, action=AuditLog.Action.CREATE).first()
        self.assertIsNotNone(log)
        self.assertEqual(log.user, self.user)
        self.assertEqual(log.tenant, self.tenant)
        self.assertEqual(log.ip_address, "127.0.0.1")
        self.assertEqual(log.user_agent, "TestAgent")

    def test_audit_update(self):
        """Test that updating a model instance generates an UPDATE audit log with changeset."""
        category = Category.objects.create(tenant=self.tenant, name="Old Name")
        AuditLog.objects.all().delete()

        set_audit_context(user=self.user)
        category.name = "New Name"
        category.save()

        log = AuditLog.objects.filter(object_id=category.pk, action=AuditLog.Action.UPDATE).first()
        self.assertIsNotNone(log)
        self.assertIn("name", log.change_set)
        self.assertEqual(log.change_set["name"], ["Old Name", "New Name"])

    def test_audit_soft_delete_and_restore(self):
        """Test that soft deleting and restoring generate appropriate logs."""
        category = Category.objects.create(tenant=self.tenant, name="To be deleted")
        AuditLog.objects.all().delete()

        # Soft delete
        set_audit_context(user=self.user)
        category.delete() # Category inherits from SoftDeleteModel

        log_delete = AuditLog.objects.filter(object_id=category.pk, action=AuditLog.Action.DELETE).first()
        # Note: Depending on implementation, soft-delete might be logged as UPDATE if it just sets is_deleted=True
        # But our signal handles RESTORE as a special action. Let's check how it handles' DELETE.
        # In apps/core/signals/audit.py, log_audit is called with DELETE only for hard deletes (post_delete).
        # Soft delete calls save(), so it's logged as UPDATE.
        
        log_update = AuditLog.objects.filter(object_id=category.pk, action=AuditLog.Action.UPDATE).first()
        self.assertIsNotNone(log_update)
        self.assertIn("is_deleted", log_update.change_set)
        
        # Restore
        AuditLog.objects.all().delete()
        category.restore()
        
        log_restore = AuditLog.objects.filter(object_id=category.pk, action=AuditLog.Action.RESTORE).first()
        self.assertIsNotNone(log_restore)

    def test_middleware_context_capturing(self):
        """Test that the middleware correctly sets the audit context."""
        middleware = AuditMiddleware(lambda r: None)
        request = self.factory.get("/")
        request.user = self.user
        request.META["REMOTE_ADDR"] = "192.168.1.1"
        request.META["HTTP_USER_AGENT"] = "Mozilla/5.0"

        middleware.process_request(request)
        
        # Now perform an action and check the log context
        category = Category.objects.create(tenant=self.tenant, name="Middleware Test")
        log = AuditLog.objects.get(object_id=category.pk)
        
        self.assertEqual(log.user, self.user)
        self.assertEqual(log.ip_address, "192.168.1.1")
        self.assertEqual(log.user_agent, "Mozilla/5.0")

    def test_audit_failsafe_no_context(self):
        """Test that auditing doesn't crash even if context is missing."""
        # Clear context
        set_audit_context(user=None, ip_address=None, user_agent=None)
        
        category = Category.objects.create(tenant=self.tenant, name="No Context Test")
        log = AuditLog.objects.get(object_id=category.pk)
        
        self.assertIsNone(log.user)
        self.assertIsNone(log.ip_address)
        self.assertIsNone(log.user_agent)
        # Actually in signals: ua = getattr_audit_context("user_agent") -> None
        # In AuditLog.objects.create(user_agent=ua) -> NULL in DB (which we allowed)
        self.assertIsNone(log.user_agent)
