"""
Platform Admin views package.

Each sub-module owns a logical domain:
  - overview.py  : Platform/tenant overview, global user list, user stats
  - tenants.py   : Tenant toggle, destroy, impersonate
  - users.py     : User management actions (toggle, verify, reset, impersonate, revoke, export, employee create)
  - audit.py     : Audit log list
  - plans.py     : Subscription plan CRUD
  - subscriptions.py : Subscription management
"""

from .audit import AuditLogListAPIView
from .overview import GlobalUserListAPIView
from .overview import PlatformOverviewAPIView
from .overview import TenantListAPIView
from .overview import UserStatsAPIView
from .tenants import TenantDestroyAPIView
from .tenants import TenantImpersonationTokenAPIView
from .tenants import TenantStatusUpdateAPIView
from .users import GlobalEmployeeCreateAPIView
from .users import UserChangeRoleAPIView
from .users import UserExportCSVAPIView
from .users import UserImpersonationTokenAPIView
from .users import UserPasswordChangeRequirementAPIView
from .users import UserPasswordResetEmailAPIView
from .users import UserRevokeSessionsAPIView
from .users import UserStatusUpdateAPIView
from .users import UserVerificationAPIView

__all__ = [
    "AuditLogListAPIView",
    "GlobalEmployeeCreateAPIView",
    "GlobalUserListAPIView",
    "PlatformOverviewAPIView",
    "TenantDestroyAPIView",
    "TenantImpersonationTokenAPIView",
    "TenantListAPIView",
    "TenantStatusUpdateAPIView",
    "UserChangeRoleAPIView",
    "UserExportCSVAPIView",
    "UserImpersonationTokenAPIView",
    "UserPasswordChangeRequirementAPIView",
    "UserPasswordResetEmailAPIView",
    "UserRevokeSessionsAPIView",
    "UserStatsAPIView",
    "UserStatusUpdateAPIView",
    "UserVerificationAPIView",
]
