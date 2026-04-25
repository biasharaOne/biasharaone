from django.urls import path
from .views import PlatformOverviewAPIView, TenantListAPIView, GlobalUserListAPIView, TenantToggleStatusAPIView

app_name = "platform_admin"

urlpatterns = [
    path("overview/", PlatformOverviewAPIView.as_view(), name="overview"),
    path("tenants/", TenantListAPIView.as_view(), name="tenants-list"),
    path("tenants/<uuid:pk>/toggle/", TenantToggleStatusAPIView.as_view(), name="tenant-toggle"),
    path("users/", GlobalUserListAPIView.as_view(), name="users-list"),
]
