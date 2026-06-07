from rest_framework import permissions, status
from rest_framework.decorators import action
from rest_framework.mixins import CreateModelMixin, DestroyModelMixin, ListModelMixin, RetrieveModelMixin, UpdateModelMixin
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from dj_rest_auth.jwt_auth import set_jwt_cookies

from apps.billing.api.mixins import QuotaEnforcementMixin
from apps.core.api.mixins import CapabilityPermissionMixin
from apps.core.api.views import TenantScopedViewSet
from apps.users.models import User, ImpersonationToken
from apps.core.signals.audit import log_audit
from apps.core.models.audit import AuditLog

from .serializers import TenantRegistrationSerializer, UserSerializer


class TenantRegistrationAPIView(APIView):
    permission_classes = []
    authentication_classes = []
    serializer_class = TenantRegistrationSerializer

    def post(self, request, *args, **kwargs):
        serializer = TenantRegistrationSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        result = serializer.save()
        user = result["user"]
        tenant = result["tenant"]

        refresh = RefreshToken.for_user(user)
        response = Response(
            {
                "message": "Tenant registered successfully. Please check your email to verify your account.",
                "tenant": {
                    "id": tenant.id,
                    "name": tenant.name,
                    "subdomain": tenant.subdomain,
                },
                "user": {
                    "id": user.id,
                    "name": user.name,
                    "email": user.email,
                    "role": user.role,
                    "is_onboarded": user.is_onboarded,
                    "is_superuser": user.is_superuser,
                },
                "tokens": {
                    "access": str(refresh.access_token),
                    "refresh": str(refresh),
                },
            },
            status=status.HTTP_201_CREATED,
        )
        set_jwt_cookies(response, str(refresh.access_token), str(refresh))
        return response


class UserViewSet(
    QuotaEnforcementMixin,
    CapabilityPermissionMixin,
    TenantScopedViewSet,
    RetrieveModelMixin,
    ListModelMixin,
    UpdateModelMixin,
    CreateModelMixin,
    DestroyModelMixin,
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


class ImpersonationExchangeAPIView(APIView):
    """
    Exchanges a one-time Magic Token for a full JWT session.
    Used for secure support impersonation.
    """
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def post(self, request, *args, **kwargs):
        token_uuid = request.data.get("token")
        if not token_uuid:
            return Response({"error": "Token is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            impersonation = ImpersonationToken.objects.get(token=token_uuid)
            
            if not impersonation.is_valid:
                return Response({"error": "Token has expired or already been used."}, status=status.HTTP_400_BAD_REQUEST)

            target_user = impersonation.target_user
            
            # 1. Generate new JWT tokens for the target user
            refresh = RefreshToken.for_user(target_user)
            
            # Add impersonation claims to the token for backend context
            refresh["is_impersonated"] = True
            refresh["admin_id"] = str(impersonation.admin_user.id)
            
            # 2. Audit the exchange for security tracking
            log_audit(
                target_user, 
                AuditLog.Action.LOGIN,
                user=impersonation.admin_user,
                change_set={
                    "type": "impersonation_exchange",
                    "admin_email": impersonation.admin_user.email
                }
            )

            # 3. Mark token as used immediately
            impersonation.mark_as_used()

            # 4. Prepare response with user context
            response = Response({
                "message": "Impersonation session authorized.",
                "user": {
                    "id": str(target_user.id),
                    "email": target_user.email,
                    "tenant_name": target_user.tenant.name if target_user.tenant else None,
                    "role": target_user.role,
                    "is_onboarded": True # Bypass for support
                }
            }, status=status.HTTP_200_OK)

            # 5. Overwrite Admin cookies with the target user session
            set_jwt_cookies(response, str(refresh.access_token), str(refresh))
            
            return response

        except (ImpersonationToken.DoesNotExist, ValueError):
            return Response({"error": "Invalid token provided."}, status=status.HTTP_404_NOT_FOUND)
