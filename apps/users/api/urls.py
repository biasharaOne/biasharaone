from django.conf import settings
from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter
from rest_framework.routers import SimpleRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    CashierPinLoginAPIView,
    ImpersonationSessionCreationAPIView,
    SetCashierPinAPIView,
    TenantRegistrationCreationAPIView,
    ThrottledLoginView,
    ThrottledPasswordResetView,
    UserMeAPIView,
    UserViewSet,
    GoogleLogin,
)

router = DefaultRouter() if settings.DEBUG else SimpleRouter()

router.register("", UserViewSet, basename="user")

app_name = "users"

from django.http import JsonResponse


def dummy_view(request, *args, **kwargs):
    return JsonResponse({"detail": "This is a placeholder endpoint required for internal URL reversing."})


urlpatterns = [
    # Auth endpoints moved from root urls.py
    path("auth/tenant-registrations/", TenantRegistrationCreationAPIView.as_view(), name="tenant-register"),
    path("auth/impersonation-sessions/", ImpersonationSessionCreationAPIView.as_view(), name="impersonate-exchange"),
    path("me/", UserMeAPIView.as_view(), name="user-me"),
    path("auth/login/", ThrottledLoginView.as_view(), name="rest_login"),
    path("auth/cashier-login/", CashierPinLoginAPIView.as_view(), name="cashier-login"),
    path("auth/set-pin/", SetCashierPinAPIView.as_view(), name="set-cashier-pin"),
    path("auth/google/", GoogleLogin.as_view(), name="google_login"),
    path("auth/password/reset/", ThrottledPasswordResetView.as_view(), name="rest_password_reset"),
    # The default confirm view requires uidb64 and token in the url, but dj-rest-auth sometimes posts them.
    # The urls.py below defines it for GET/POST.
    path("auth/", include("dj_rest_auth.urls")),
    path("auth/registration/", include("dj_rest_auth.registration.urls")),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    # Placeholder for the email confirmation link required by allauth
    path("auth/registration/account-confirm-email/<str:key>/", dummy_view, name="account_confirm_email"),
    # Placeholder for password reset confirm required by dj-rest-auth
    path("auth/password/reset/confirm/<str:uidb64>/<str:token>/", dummy_view, name="password_reset_confirm"),
]

urlpatterns += router.urls
