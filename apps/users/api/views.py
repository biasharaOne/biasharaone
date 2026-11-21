import logging

from dj_rest_auth.jwt_auth import set_jwt_cookies
from dj_rest_auth.views import LoginView
from dj_rest_auth.views import PasswordResetConfirmView
from dj_rest_auth.views import PasswordResetView
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import permissions
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.generics import GenericAPIView
from rest_framework.mixins import CreateModelMixin
from rest_framework.mixins import DestroyModelMixin
from rest_framework.mixins import ListModelMixin
from rest_framework.mixins import RetrieveModelMixin
from rest_framework.mixins import UpdateModelMixin
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.billing.api.mixins import QuotaEnforcementMixin
from apps.core.api.mixins import CapabilityPermissionMixin
from apps.core.api.throttling import AuthRateThrottle
from apps.core.api.views import TenantScopedViewSet
from apps.core.models.audit import AuditLog
from apps.core.signals.audit import log_audit
from apps.users.models import ImpersonationToken
from apps.users.models import User

from .serializers import TenantRegistrationSerializer
from .serializers import UserSerializer
from .serializers.pin import CashierPinLoginSerializer
from .serializers.pin import SetCashierPinSerializer
from .serializers.staff import StaffCreateSerializer


class ThrottledLoginView(LoginView):
    throttle_classes = [AuthRateThrottle]


class ThrottledPasswordResetView(PasswordResetView):
    throttle_classes = [AuthRateThrottle]


class ThrottledPasswordResetConfirmView(PasswordResetConfirmView):
    throttle_classes = [AuthRateThrottle]


from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from allauth.socialaccount.providers.oauth2.client import OAuth2Client
from dj_rest_auth.registration.views import SocialLoginView

class GoogleLogin(SocialLoginView):
    adapter_class = GoogleOAuth2Adapter
    client_class = OAuth2Client
    callback_url = "postmessage" # Required for modern @react-oauth/google token flow


class TenantRegistrationCreationAPIView(APIView):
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
    filterset_fields = {
        "role": ["exact", "in"],
        "is_active": ["exact"],
        "is_superuser": ["exact"],
    }
    search_fields = ["name", "email", "phone_number"]
    ordering_fields = ["name", "email", "created_at"]
    ordering = ["-created_at"]

    capability_map = {
        "list": "users.view",
        "retrieve": "users.view",
        "create": "users.manage",
        "update": "users.manage",
        "partial_update": "users.manage",
        "destroy": "users.manage",
        "create_staff": "users.manage",
    }

    @action(detail=False, methods=["post"], url_path="staff")
    def create_staff(self, request, *args, **kwargs):
        """
        Create a new staff member within the current tenant.
        """
        serializer = StaffCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Return the created user using the standard UserSerializer format
        response_serializer = self.get_serializer(user)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        from rest_framework.exceptions import PermissionDenied

        from apps.users.models.choices import UserRole

        instance = serializer.instance
        # Security Threat Mitigation: Prevent modifying a TENANT_OWNER or oneself
        if instance.role == UserRole.TENANT_OWNER and getattr(self.request.user, "role", None) != UserRole.TENANT_OWNER:
            raise PermissionDenied("You do not have permission to modify a Tenant Owner.")
        if instance.id == getattr(self.request.user, "id", None) and "is_active" in serializer.validated_data:
            if not serializer.validated_data["is_active"]:
                raise PermissionDenied("You cannot deactivate your own account.")

        serializer.save()

    def perform_destroy(self, instance):
        from rest_framework.exceptions import PermissionDenied

        from apps.users.models.choices import UserRole

        # Security Threat Mitigation: Prevent deleting a TENANT_OWNER or oneself
        if instance.role == UserRole.TENANT_OWNER:
            raise PermissionDenied("Tenant Owners cannot be deleted through this endpoint.")
        if instance.id == self.request.user.id:
            raise PermissionDenied("You cannot delete your own account.")

        instance.delete()


class UserMeAPIView(GenericAPIView):
    """
    Get current authenticated user.
    """

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = UserSerializer

    def get(self, request, *args, **kwargs):
        serializer = self.get_serializer(request.user)
        return Response(status=status.HTTP_200_OK, data=serializer.data)


class ImpersonationSessionCreationAPIView(APIView):
    """
    Exchanges a one-time Magic Token for a full JWT session.
    Used for secure support impersonation.
    """

    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    @extend_schema(request=None, responses={200: OpenApiTypes.OBJECT})
    def post(self, request, *args, **kwargs):
        token_uuid = request.data.get("token")
        if not token_uuid:
            return Response({"detail": "Token is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            impersonation = ImpersonationToken.objects.get(token=token_uuid)

            if not impersonation.is_valid:
                return Response(
                    {"detail": "Token has expired or already been used."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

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
                    "admin_email": impersonation.admin_user.email,
                },
            )

            # 3. Mark token as used immediately
            impersonation.mark_as_used()

            # 4. Prepare response with user context
            response = Response(
                {
                    "message": "Impersonation session authorized.",
                    "user": {
                        "id": str(target_user.id),
                        "email": target_user.email,
                        "tenant_name": target_user.tenant.name if target_user.tenant else None,
                        "role": target_user.role,
                        "is_onboarded": True,  # Bypass for support
                    },
                },
                status=status.HTTP_200_OK,
            )

            # 5. Overwrite Admin cookies with the target user session
            set_jwt_cookies(response, str(refresh.access_token), str(refresh))

            return response

        except (ImpersonationToken.DoesNotExist, ValueError):
            return Response({"detail": "Invalid token provided."}, status=status.HTTP_404_NOT_FOUND)


from django.conf import settings
from django.utils.translation import gettext_lazy as _
from rest_framework.exceptions import PermissionDenied

logger = logging.getLogger(__name__)


class CashierPinLoginAPIView(APIView):
    """
    Offline and online rapid cashier login using numeric PIN.
    Issues JWT access/refresh tokens scoped to the cashier and tenant.
    """

    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthRateThrottle]

    @extend_schema(
        request=CashierPinLoginSerializer,
        responses={200: OpenApiTypes.OBJECT},
        description="Authenticate a POS cashier terminal using a numeric PIN.",
    )
    def post(self, request, *args, **kwargs):
        serializer = CashierPinLoginSerializer(data=request.data)
        if not serializer.is_valid():
            logger.warning(
                "Cashier login rejected for identifier '%s': %s",
                request.data.get("identifier"),
                serializer.errors,
            )
            serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]

        refresh = RefreshToken.for_user(user)
        refresh["tenant_id"] = str(user.tenant.id) if user.tenant else None
        refresh["role"] = user.role
        refresh["name"] = user.name
        refresh["is_offline_edge"] = getattr(settings, "IS_EDGE_NODE", False)

        response = Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserSerializer(user, context={"request": request}).data,
            },
            status=status.HTTP_200_OK,
        )

        set_jwt_cookies(response, str(refresh.access_token), str(refresh))
        return response


class SetCashierPinAPIView(APIView):
    """
    Sets or updates the cashier PIN for a user.
    Owners/Managers can update PINs for staff in their tenant.
    Staff can also update their own PIN.
    """

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        request=SetCashierPinSerializer,
        responses={200: OpenApiTypes.OBJECT},
        description="Set or change a cashier's 4-6 digit numeric PIN.",
    )
    def post(self, request, *args, **kwargs):
        target_user = request.user
        target_user_id = request.data.get("user_id")

        if target_user_id and str(target_user_id) != str(request.user.id):
            if not (request.user.is_owner() or request.user.is_staff_manager() or request.user.is_superuser):
                raise PermissionDenied(_("Only owners or managers can set staff PINs."))
            try:
                target_user = User.objects.get(id=target_user_id, tenant=request.user.tenant)
            except User.DoesNotExist:
                return Response({"detail": _("Staff member not found.")}, status=status.HTTP_404_NOT_FOUND)

        serializer = SetCashierPinSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(target_user)

        return Response(
            {"detail": _("Cashier PIN set successfully.")},
            status=status.HTTP_200_OK,
        )

