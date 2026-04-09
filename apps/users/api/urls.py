from django.urls import path
from rest_framework.routers import DefaultRouter, SimpleRouter
from django.conf import settings
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import UserViewSet, TenantRegistrationAPIView

if settings.DEBUG:
    router = DefaultRouter()
else:
    router = SimpleRouter()

router.register("", UserViewSet, basename="user")

app_name = "users"

urlpatterns = [
    # Auth endpoints moved from root urls.py
    path("auth/register/", TenantRegistrationAPIView.as_view(), name="tenant-register"),
    path("auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
]

urlpatterns += router.urls
