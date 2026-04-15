from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import exceptions

from apps.billing.services.quota_service import QuotaService


class QuotaEnforcementMixin:
    """
    Mixin for ViewSets that require quota enforcement on creation.
    """

    def perform_create(self, serializer):
        tenant = self.request.user.tenant  # type: ignore[attr-defined]

        # Determine what we are creating and call the appropriate quota check
        model_name = self.get_queryset().model._meta.model_name  # type: ignore[attr-defined]  # noqa: SLF001

        try:
            if model_name == "product":
                QuotaService.check_product_quota(tenant)
                # Check for image upload in data
                if "image" in self.request.data or "images" in self.request.data:  # type: ignore[attr-defined]
                    QuotaService.check_image_quota(tenant)

            elif model_name == "productvariant":
                # Only check image quota for variants
                if "image" in self.request.data or "images" in self.request.data:  # type: ignore[attr-defined]
                    QuotaService.check_image_quota(tenant)

            elif model_name == "category":
                # Categories don't have a specific quota yet, but we could add one
                pass

            elif model_name == "user":
                QuotaService.check_staff_quota(tenant)

        except DjangoValidationError as e:
            raise exceptions.ValidationError(e.message) from e

        super().perform_create(serializer)  # type: ignore[misc]
