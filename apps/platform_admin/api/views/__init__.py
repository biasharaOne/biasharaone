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

from .overview import (
    PlatformOverviewAPIView,
    TenantListAPIView,
    GlobalUserListAPIView,
    UserStatsAPIView,
)
from .tenants import (
    TenantToggleStatusAPIView,
    TenantDestroyAPIView,
    TenantImpersonateAPIView,
)
from .users import (
    GlobalEmployeeCreateAPIView,
    UserToggleStatusAPIView,
    UserManualVerifyAPIView,
    UserResetPasswordAPIView,
    UserImpersonateAPIView,
    UserForcePasswordChangeAPIView,
    UserChangeRoleAPIView,
    UserRevokeSessionsAPIView,
    UserExportCSVAPIView,
)
from .audit import AuditLogListAPIView

__all__ = [
    "PlatformOverviewAPIView",
    "TenantListAPIView",
    "GlobalUserListAPIView",
    "UserStatsAPIView",
    "TenantToggleStatusAPIView",
    "TenantDestroyAPIView",
    "TenantImpersonateAPIView",
    "GlobalEmployeeCreateAPIView",
    "UserToggleStatusAPIView",
    "UserManualVerifyAPIView",
    "UserResetPasswordAPIView",
    "UserImpersonateAPIView",
    "UserForcePasswordChangeAPIView",
    "UserChangeRoleAPIView",
    "UserRevokeSessionsAPIView",
    "UserExportCSVAPIView",
    "AuditLogListAPIView",
]
