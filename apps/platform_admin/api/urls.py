from django.urls import path
from .views import (
    PlatformOverviewAPIView, 
    TenantListAPIView, 
    GlobalUserListAPIView, 
    TenantToggleStatusAPIView,
    AuditLogListAPIView,
    TenantDestroyAPIView,
    TenantImpersonateAPIView,
    UserStatsAPIView,
    UserToggleStatusAPIView,
    UserManualVerifyAPIView,
    UserResetPasswordAPIView,
    UserImpersonateAPIView,
    UserForcePasswordChangeAPIView,
    UserChangeRoleAPIView,
    UserRevokeSessionsAPIView,
    UserExportCSVAPIView
)

app_name = "platform_admin"

urlpatterns = [
    path("overview/", PlatformOverviewAPIView.as_view(), name="overview"),
    path("tenants/", TenantListAPIView.as_view(), name="tenants-list"),
    path("tenants/<uuid:pk>/", TenantDestroyAPIView.as_view(), name="tenant-detail"),
    path("tenants/<uuid:pk>/toggle/", TenantToggleStatusAPIView.as_view(), name="tenant-toggle"),
    path("tenants/<uuid:pk>/impersonate/", TenantImpersonateAPIView.as_view(), name="tenant-impersonate"),
    path("users/", GlobalUserListAPIView.as_view(), name="users-list"),
    path("users/stats/", UserStatsAPIView.as_view(), name="users-stats"),
    path("users/export/", UserExportCSVAPIView.as_view(), name="users-export"),
    path("users/<uuid:pk>/toggle/", UserToggleStatusAPIView.as_view(), name="user-toggle"),
    path("users/<uuid:pk>/verify/", UserManualVerifyAPIView.as_view(), name="user-verify"),
    path("users/<uuid:pk>/reset-password/", UserResetPasswordAPIView.as_view(), name="user-reset-password"),
    path("users/<uuid:pk>/impersonate/", UserImpersonateAPIView.as_view(), name="user-impersonate"),
    path("users/<uuid:pk>/force-password-change/", UserForcePasswordChangeAPIView.as_view(), name="user-force-password-change"),
    path("users/<uuid:pk>/role/", UserChangeRoleAPIView.as_view(), name="user-change-role"),
    path("users/<uuid:pk>/sessions/", UserRevokeSessionsAPIView.as_view(), name="user-revoke-sessions"),
    path("audit-logs/", AuditLogListAPIView.as_view(), name="audit-log-list"),
]
