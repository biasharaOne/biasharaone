from django.urls import path
from .views import (
    PlatformOverviewAPIView, 
    TenantListAPIView, 
    GlobalUserListAPIView, 
    TenantToggleStatusAPIView,
    AuditLogListAPIView,
    TenantDestroyAPIView,
    TenantImpersonateAPIView
)

app_name = "platform_admin"

urlpatterns = [
    path("overview/", PlatformOverviewAPIView.as_view(), name="overview"),
    path("tenants/", TenantListAPIView.as_view(), name="tenants-list"),
    path("tenants/<uuid:pk>/", TenantDestroyAPIView.as_view(), name="tenant-detail"),
    path("tenants/<uuid:pk>/toggle/", TenantToggleStatusAPIView.as_view(), name="tenant-toggle"),
    path("tenants/<uuid:pk>/impersonate/", TenantImpersonateAPIView.as_view(), name="tenant-impersonate"),
    path("users/", GlobalUserListAPIView.as_view(), name="users-list"),
    path("audit-logs/", AuditLogListAPIView.as_view(), name="audit-log-list"),
]
