from rest_framework import status, permissions
from rest_framework.decorators import action
from rest_framework.views import APIView
from rest_framework.mixins import ListModelMixin, RetrieveModelMixin, UpdateModelMixin, CreateModelMixin, DestroyModelMixin
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.api.views import TenantScopedViewSet
from apps.access.permissions import HasCapabilityPermission
from apps.users.models import User
from .serializers import UserSerializer, TenantRegistrationSerializer


class TenantRegistrationAPIView(APIView):
    permission_classes = [] 
    authentication_classes = []

    def post(self, request):
        serializer = TenantRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = serializer.save()
        user = result["user"]
        tenant = result["tenant"]
        
        refresh = RefreshToken.for_user(user)

        return Response({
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
            },
            "tokens": {
                "refresh": str(refresh),
                "access": str(refresh.access_token),
            }
        }, status=status.HTTP_201_CREATED)


class UserViewSet(TenantScopedViewSet, RetrieveModelMixin, ListModelMixin, UpdateModelMixin, CreateModelMixin, DestroyModelMixin):
    serializer_class = UserSerializer
    queryset = User.objects.all()
    lookup_field = "pk"

    def get_permissions(self):
        """
        Dynamically assign permissions based on the action being performed.
        - 'me': Any authenticated user.
        - 'list', 'retrieve': requires 'users.view'.
        - 'create', 'update', 'partial_update', 'destroy': requires 'users.manage'.
        """
        if self.action == "me":
            return [permissions.IsAuthenticated()]
        
        if self.action in ["list", "retrieve"]:
            return [HasCapabilityPermission("users.view")()]
            
        if self.action in ["create", "update", "partial_update", "destroy"]:
            return [HasCapabilityPermission("users.manage")()]
            
        return super().get_permissions()

    @action(detail=False)
    def me(self, request):
        serializer = UserSerializer(request.user, context={"request": request})
        return Response(status=status.HTTP_200_OK, data=serializer.data)
