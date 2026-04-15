from apps.access.registry import check_capability


class CapabilityMixin:
    """
    Mixin for the User model providing capability-based authorization checks.
    """

    def has_capability(self, capability: str) -> bool:
        """
        Main interface to check if a user can perform a specific action.
        Superusers have bypass logic.
        """
        if self.is_superuser:  # type: ignore[attr-defined]
            return True

        # Role-based check
        has_role_capability = check_capability(self.role, capability)  # type: ignore[attr-defined]
        if not has_role_capability:
            return False

        # Plan-based restriction check (Capability Mask)
        if self.tenant:  # type: ignore[attr-defined]
            from apps.billing.services.quota_service import QuotaService

            if not QuotaService.can_access_capability(self.tenant, capability):  # type: ignore[attr-defined]
                return False

        return True

    def has_any_capability(self, capabilities: list[str]) -> bool:
        """Check if user has at least one of the provided capabilities."""
        return any(self.has_capability(cap) for cap in capabilities)

    def has_all_capabilities(self, capabilities: list[str]) -> bool:
        """Check if user has all of the provided capabilities."""
        return all(self.has_capability(cap) for cap in capabilities)
