from rest_framework import status, permissions
from rest_framework.decorators import action
from rest_framework.views import APIView
from rest_framework.mixins import ListModelMixin, RetrieveModelMixin, UpdateModelMixin, CreateModelMixin, DestroyModelMixin
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.api.views import TenantScopedViewSet
from apps.core.api.mixins import CapabilityPermissionMixin
from apps.access.permissions import HasCapabilityPermission
from apps.billing.api.mixins import QuotaEnforcementMixin
from apps.users.models import User
from .serializers import UserSerializer, TenantRegistrationSerializer


class TenantRegistrationAPIView(APIView):
    permission_classes = [] 
    authentication_classes = []

    def post(self, request, *args, **kwargs):
        serializer = TenantRegistrationSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        result = serializer.save()
        user = result["user"]
        tenant = result["tenant"]
        
        return Response({
            "message": "Tenant registered successfully. Please check your email to verify your account.",
            "tenant": {
                "id": tenant.id,
                "name": tenant.name,
                "subdomain": tenant.subdomain
            },
            "user": {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "role": user.role
            }
        }, status=status.HTTP_201_CREATED)


class UserViewSet(
    QuotaEnforcementMixin,
    CapabilityPermissionMixin,
    TenantScopedViewSet,
    RetrieveModelMixin,
    ListModelMixin,
    UpdateModelMixin,
    CreateModelMixin,
    DestroyModelMixin
):
    serializer_class = UserSerializer
    queryset = User.objects.all()
    lookup_field = "pk"

    capability_map = {
        "list": "users.view",
        "retrieve": "users.view",
        "create": "users.manage",
        "update": "users.manage",
        "partial_update": "users.manage",
        "destroy": "users.manage",
        "me": "authenticated",  # Custom handling in mixin or override
    }

    def get_permissions(self):
        if self.action == "me":
            return [permissions.IsAuthenticated()]
        return super().get_permissions()

    @action(detail=False)
    def me(self, request, **kwargs):
        serializer = UserSerializer(request.user, context={"request": request})
        return Response(status=status.HTTP_200_OK, data=serializer.data)
