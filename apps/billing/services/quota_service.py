from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


class QuotaService:
    """
    Service layer for verifying tenant resource quotas and feature access.
    """

    @staticmethod
    def check_product_quota(tenant):
        """Verify if a tenant can create a new product."""
        if not hasattr(tenant, "subscription"):
            return  # Allow if no subscription logic (should not happen after bootstrap)

        plan = tenant.subscription.plan
        if plan.max_products == 0:
            return  # Unlimited

        current_count = tenant.products.count()
        if current_count >= plan.max_products:
            raise ValidationError(
                _("You have reached the limit of %(limit)s products allowed by your '%(plan)s' plan.")
                % {
                    "limit": plan.max_products,
                    "plan": plan.name,
                },
            )

    @staticmethod
    def check_staff_quota(tenant):
        """Verify if a tenant can add a new staff member."""
        from apps.users.models.choices import UserRole

        # Count all users EXCEPT customers
        current_staff_count = tenant.users.exclude(role=UserRole.CUSTOMER).count()

        if not hasattr(tenant, "subscription"):
            return

        plan = tenant.subscription.plan
        if current_staff_count >= plan.max_staff:
            raise ValidationError(
                _("You have reached the limit of %(limit)s staff members allowed by your '%(plan)s' plan.")
                % {
                    "limit": plan.max_staff,
                    "plan": plan.name,
                },
            )

    @staticmethod
    def check_image_quota(tenant):
        """Verify if a tenant can upload product images."""
        if not hasattr(tenant, "subscription"):
            return

        plan = tenant.subscription.plan
        if not plan.allow_images:
            raise ValidationError(
                _("Your '%(plan)s' plan does not allow product images. Please upgrade to Pro.")
                % {
                    "plan": plan.name,
                },
            )

    @staticmethod
    def can_access_capability(tenant, capability):
        """
        Secondary check for capabilities that might be restricted by the Subscription Plan.
        """
        if not hasattr(tenant, "subscription"):
            return True

        plan = tenant.subscription.plan
        return capability not in plan.restricted_capabilities

    @staticmethod
    def check_storage_quota(tenant, new_file_size_bytes):
        """
        Verify if an upload of size `new_file_size_bytes` is allowed.
        """
        if not hasattr(tenant, "subscription"):
            return

        plan = tenant.subscription.plan
        if plan.max_storage_mb == 0:
            return  # Unlimited

        max_bytes = plan.max_storage_mb * 1024 * 1024
        current_used = tenant.storage_used_bytes

        if (current_used + new_file_size_bytes) > max_bytes:
            raise ValidationError(
                _("Storage limit reached. Your plan allows %(limit)s MB, and this upload would exceed it.")
                % {
                    "limit": plan.max_storage_mb,
                },
            )
