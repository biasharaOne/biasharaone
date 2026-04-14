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
                _("You have reached the limit of %(limit)s products allowed by your '%(plan)s' plan.") % {
                    "limit": plan.max_products,
                    "plan": plan.name
                }
            )

    @staticmethod
    def check_staff_quota(tenant):
        """Verify if a tenant can add a new staff member."""
        from apps.users.models.choices import UserRole
        
        # Count all users EXCEPT customers
        current_staff_count = tenant.users.exclude(role=UserRole.CUSTOMER).count()
        
        if current_staff_count >= plan.max_staff:
            raise ValidationError(
                _("You have reached the limit of %(limit)s staff members allowed by your '%(plan)s' plan.") % {
                    "limit": plan.max_staff,
                    "plan": plan.name
                }
            )

    @staticmethod
    def check_image_quota(tenant):
        """Verify if a tenant can upload product images."""
        if not hasattr(tenant, "subscription"):
            return

        plan = tenant.subscription.plan
        if not plan.allow_images:
            raise ValidationError(
                _("Your '%(plan)s' plan does not allow product images. Please upgrade to Pro.") % {
                    "plan": plan.name
                }
            )

    @staticmethod
    def can_access_capability(tenant, capability):
        """
        Secondary check for capabilities that might be restricted by the Subscription Plan.
        """
        if not hasattr(tenant, "subscription"):
            return True

        plan = tenant.subscription.plan
        if capability in plan.restricted_capabilities:
            return False
            
        return True
