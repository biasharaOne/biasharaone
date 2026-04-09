from rest_framework import permissions
from rest_framework.mixins import (
    CreateModelMixin,
    DestroyModelMixin,
    ListModelMixin,
    RetrieveModelMixin,
    UpdateModelMixin,
)
from apps.core.api.views import TenantScopedViewSet
from apps.core.api.mixins import CapabilityPermissionMixin
from apps.access.permissions import HasCapabilityPermission
from apps.products.models import Category
from apps.products.api.serializers import CategorySerializer
from apps.products.api.filters import CategoryFilter

class CategoryViewSet(CapabilityPermissionMixin, TenantScopedViewSet, ListModelMixin, CreateModelMixin, RetrieveModelMixin, UpdateModelMixin, DestroyModelMixin):
    """
    ViewSet for Category model.
    """
    queryset = Category.objects.filter(is_active=True)
    serializer_class = CategorySerializer
    filterset_class = CategoryFilter
    search_fields = ["name", "slug"]
    ordering_fields = ["name", "ordering", "created_at"]

    capability_map = {
        "list": "products.view",
        "retrieve": "products.view",
        "create": "products.manage",
        "update": "products.manage",
        "partial_update": "products.manage",
        "destroy": "products.manage",
    }
