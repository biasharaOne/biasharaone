from django.urls import path
from .views import (
    PlatformOverviewAPIView, 
    TenantListAPIView, 
    GlobalUserListAPIView, 
    GlobalEmployeeCreateAPIView,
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
from .views.plans import (
    SubscriptionPlanListCreateAPIView,
    SubscriptionPlanDetailAPIView,
    SubscriptionPlanRestoreAPIView
)
from .views.subscriptions import (
    SubscriptionListAPIView,
    SubscriptionValidateAPIView,
    SubscriptionRequestListAPIView,
    SubscriptionRequestActionAPIView,
    SubscriptionPaymentHistoryAPIView,
    SubscriptionToggleBlockAPIView,
    SubscriptionStatsAPIView
)
from .views.dashboard import PlatformPulseAPIView
from .views.settings import PlatformSettingsAPIView

app_name = "platform_admin"

urlpatterns = [
    path("overview/", PlatformOverviewAPIView.as_view(), name="overview"),
    path("dashboard/pulse/", PlatformPulseAPIView.as_view(), name="dashboard-pulse"),
    path("plans/", SubscriptionPlanListCreateAPIView.as_view(), name="plans-list"),
    path("plans/<uuid:pk>/", SubscriptionPlanDetailAPIView.as_view(), name="plans-detail"),
    path("plans/<uuid:pk>/restore/", SubscriptionPlanRestoreAPIView.as_view(), name="plans-restore"),
    
    # Subscription Management
    path("subscriptions/stats/", SubscriptionStatsAPIView.as_view(), name="subscription-stats"),
    path("subscriptions/", SubscriptionListAPIView.as_view(), name="subscription-list"),
    path("subscriptions/<uuid:pk>/validate/", SubscriptionValidateAPIView.as_view(), name="subscription-validate"),
    path("subscriptions/<uuid:pk>/toggle-block/", SubscriptionToggleBlockAPIView.as_view(), name="subscription-toggle-block"),
    path("subscriptions/<uuid:subscription_id>/payments/", SubscriptionPaymentHistoryAPIView.as_view(), name="subscription-payments"),
    path("subscriptions/requests/", SubscriptionRequestListAPIView.as_view(), name="subscription-request-list"),
    path("subscriptions/requests/<uuid:pk>/action/", SubscriptionRequestActionAPIView.as_view(), name="subscription-request-action"),
    
    path("tenants/", TenantListAPIView.as_view(), name="tenants-list"),
    path("tenants/<uuid:pk>/", TenantDestroyAPIView.as_view(), name="tenant-detail"),
    path("tenants/<uuid:pk>/toggle/", TenantToggleStatusAPIView.as_view(), name="tenant-toggle"),
    path("tenants/<uuid:pk>/impersonate/", TenantImpersonateAPIView.as_view(), name="tenant-impersonate"),
    path("users/", GlobalUserListAPIView.as_view(), name="users-list"),
    path("users/employees/", GlobalEmployeeCreateAPIView.as_view(), name="employees-create"),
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
    path("settings/", PlatformSettingsAPIView.as_view(), name="platform-settings"),
]
