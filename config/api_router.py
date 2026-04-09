from django.urls import path, include
from django.conf import settings
from rest_framework.routers import DefaultRouter
from rest_framework.routers import SimpleRouter

from apps.users.api.views import UserViewSet

router = DefaultRouter() if settings.DEBUG else SimpleRouter()

# Single-resource registrations remain in the root router
router.register("users", UserViewSet)

app_name = "api"
urlpatterns = [
    # Include app-level routers
    path("products/", include("apps.products.api.urls")),
]

# Append the root router URLs at the end
urlpatterns += router.urls
