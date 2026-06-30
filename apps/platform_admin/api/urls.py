from django.urls import path
from .views import (
    PlatformOverviewAPIView, 
    TenantListAPIView, 
    GlobalUserListAPIView, 
    GlobalEmployeeCreateAPIView,
    TenantStatusUpdateAPIView,
    AuditLogListAPIView,
    TenantDestroyAPIView,
    TenantImpersonationTokenAPIView,
    UserStatsAPIView,
    UserStatusUpdateAPIView,
    UserVerificationAPIView,
    UserPasswordResetEmailAPIView,
    UserImpersonationTokenAPIView,
    UserPasswordChangeRequirementAPIView,
    UserChangeRoleAPIView,
    UserRevokeSessionsAPIView,
    UserExportCSVAPIView
)
from .views.plans import (
    SubscriptionPlanListCreateAPIView,
    SubscriptionPlanDetailAPIView,
    SubscriptionPlanRestorationAPIView
)
from .views.subscriptions import (
    SubscriptionListAPIView,
    SubscriptionValidationAPIView,
    SubscriptionRequestListAPIView,
    SubscriptionRequestStatusAPIView,
    SubscriptionPaymentHistoryAPIView,
    SubscriptionStatusUpdateAPIView,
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
    path("plans/<uuid:pk>/restoration/", SubscriptionPlanRestorationAPIView.as_view(), name="plans-restore"),
    
    # Subscription Management
    path("subscriptions/stats/", SubscriptionStatsAPIView.as_view(), name="subscription-stats"),
    path("subscriptions/", SubscriptionListAPIView.as_view(), name="subscription-list"),
    path("subscriptions/<uuid:pk>/validation/", SubscriptionValidationAPIView.as_view(), name="subscription-validate"),
    path("subscriptions/<uuid:pk>/status/", SubscriptionStatusUpdateAPIView.as_view(), name="subscription-toggle-block"),
    path("subscriptions/<uuid:subscription_id>/payments/", SubscriptionPaymentHistoryAPIView.as_view(), name="subscription-payments"),
    path("subscriptions/requests/", SubscriptionRequestListAPIView.as_view(), name="subscription-request-list"),
    path("subscriptions/requests/<uuid:pk>/status/", SubscriptionRequestStatusAPIView.as_view(), name="subscription-request-action"),
    
    path("tenants/", TenantListAPIView.as_view(), name="tenants-list"),
    path("tenants/<uuid:pk>/", TenantDestroyAPIView.as_view(), name="tenant-detail"),
    path("tenants/<uuid:pk>/status/", TenantStatusUpdateAPIView.as_view(), name="tenant-toggle"),
    path("tenants/<uuid:pk>/impersonation-token/", TenantImpersonationTokenAPIView.as_view(), name="tenant-impersonate"),
    path("users/", GlobalUserListAPIView.as_view(), name="users-list"),
    path("users/employees/", GlobalEmployeeCreateAPIView.as_view(), name="employees-create"),
    path("users/stats/", UserStatsAPIView.as_view(), name="users-stats"),
    path("users/export/", UserExportCSVAPIView.as_view(), name="users-export"),
    path("users/<uuid:pk>/status/", UserStatusUpdateAPIView.as_view(), name="user-toggle"),
    path("users/<uuid:pk>/verification/", UserVerificationAPIView.as_view(), name="user-verify"),
    path("users/<uuid:pk>/password-reset-email/", UserPasswordResetEmailAPIView.as_view(), name="user-reset-password"),
    path("users/<uuid:pk>/impersonation-token/", UserImpersonationTokenAPIView.as_view(), name="user-impersonate"),
    path("users/<uuid:pk>/password-change-requirement/", UserPasswordChangeRequirementAPIView.as_view(), name="user-force-password-change"),
    path("users/<uuid:pk>/role/", UserChangeRoleAPIView.as_view(), name="user-change-role"),
    path("users/<uuid:pk>/sessions/", UserRevokeSessionsAPIView.as_view(), name="user-revoke-sessions"),
    path("audit-logs/", AuditLogListAPIView.as_view(), name="audit-log-list"),
    path("settings/", PlatformSettingsAPIView.as_view(), name="platform-settings"),
]
