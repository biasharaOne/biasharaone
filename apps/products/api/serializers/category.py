from typing import Any

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.products.models import Category


class CategorySerializer(serializers.ModelSerializer):
    """
    Serializer for hierarchical categories.
    """

    children = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "parent",
            "children",
            "ordering",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "slug", "created_at"]

    @extend_schema_field(serializers.ListSerializer(child=serializers.DictField()))
    def get_children(self, obj) -> Any:
        """Recursively serialize child categories."""
        if obj.children.exists():
            return CategorySerializer(obj.children.all(), many=True).data
        return []
