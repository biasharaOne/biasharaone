from django.conf import settings
from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter
from rest_framework.routers import SimpleRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .views import TenantRegistrationAPIView
from .views import UserViewSet

router = DefaultRouter() if settings.DEBUG else SimpleRouter()

router.register("", UserViewSet, basename="user")

app_name = "users"

urlpatterns = [
    # Auth endpoints moved from root urls.py
    path("auth/register/", TenantRegistrationAPIView.as_view(), name="tenant-register"),
    path("auth/", include("dj_rest_auth.urls")),
    path("auth/registration/", include("dj_rest_auth.registration.urls")),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    # Placeholder for the email confirmation link required by allauth
    path("auth/registration/account-confirm-email/<str:key>/", lambda x: x, name="account_confirm_email"),
]

urlpatterns += router.urls
