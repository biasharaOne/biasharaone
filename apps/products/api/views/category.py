from rest_framework import permissions
from rest_framework.mixins import (
    CreateModelMixin,
    DestroyModelMixin,
    ListModelMixin,
    RetrieveModelMixin,
    UpdateModelMixin,
)
from apps.core.api.views import TenantScopedViewSet
from apps.access.permissions import HasCapabilityPermission
from apps.products.models import Category
from apps.products.api.serializers import CategorySerializer
from apps.products.api.filters import CategoryFilter

class CategoryViewSet(
    TenantScopedViewSet,
    ListModelMixin,
    CreateModelMixin,
    RetrieveModelMixin,
    UpdateModelMixin,
    DestroyModelMixin,
):
    """
    ViewSet for managing product categories.
    """
    serializer_class = CategorySerializer
    queryset = Category.objects.all().select_related("parent").prefetch_related("children")
    filterset_class = CategoryFilter
    search_fields = ["name", "slug"]
    ordering_fields = ["name", "ordering"]
    ordering = ["ordering", "name"]
    
    def get_permissions(self):
        """
        - Any authenticated user can view categories.
        - Only users with 'products.manage' can create/update/delete.
        """
        if self.action in ["list", "retrieve"]:
            return [permissions.IsAuthenticated()]
        return [HasCapabilityPermission("products.manage")()]
