import logging

from dj_rest_auth.jwt_auth import JWTCookieAuthentication
from django.conf import settings
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.permissions import IsSystemAdmin
from apps.core.models.audit import AuditLog
from apps.core.signals.audit import log_audit
from apps.platform_admin.api.serializers import PlatformEmployeeCreateSerializer
from apps.users.api.serializers.user import UserSerializer
from apps.users.models import ImpersonationToken
from apps.users.models import User
from apps.users.models.choices import UserRole

logger = logging.getLogger(__name__)


class GlobalEmployeeCreateAPIView(APIView):
    """
    Dedicated endpoint for System Admins to create Biashara One Platform Employees.
    These users operate globally and are not linked to any specific tenant.
    """

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]
    serializer_class = PlatformEmployeeCreateSerializer

    def post(self, request, *args, **kwargs):
        serializer = PlatformEmployeeCreateSerializer(data=request.data, context={"request": request})
        if serializer.is_valid():
            user = serializer.save()

            log_audit(user, AuditLog.Action.CREATE, user=request.user)

            return Response(
                {
                    "id": str(user.id),
                    "email": user.email,
                    "name": user.name,
                    "role": user.role.upper(),
                    "status": "created_and_invited",
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserStatusUpdateAPIView(APIView):
    """
    Toggle is_active on a specific user.
    Prevents self-deactivation for security.
    """

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    @extend_schema(request=None, responses={200: UserSerializer})
    def patch(self, request, pk, *args, **kwargs):
        try:
            user = User.objects.get(pk=pk)

            if user == request.user:
                return Response(
                    {"detail": "You cannot deactivate your own account."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            user.is_active = not user.is_active
            user.save()

            log_audit(user, AuditLog.Action.SYSTEM, user=request.user, change_set={"is_active": user.is_active})

            return Response(UserSerializer(user).data, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return Response({"detail": "User not found"}, status=status.HTTP_404_NOT_FOUND)


class UserVerificationAPIView(APIView):
    """
    Manually mark a user as verified.
    Synchronizes both User.is_verified and Allauth EmailAddress.verified.
    """

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    @extend_schema(request=None, responses={200: UserSerializer})
    def post(self, request, pk, *args, **kwargs):
        from allauth.account.models import EmailAddress

        try:
            user = User.objects.get(pk=pk)
            user.is_verified = True
            user.save()

            # Synchronize with allauth
            EmailAddress.objects.update_or_create(
                user=user,
                email=user.email,
                defaults={"verified": True},
            )

            log_audit(user, AuditLog.Action.SYSTEM, user=request.user, change_set={"is_verified": True})

            return Response(UserSerializer(user).data, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return Response({"detail": "User not found"}, status=status.HTTP_404_NOT_FOUND)


class UserPasswordResetEmailAPIView(APIView):
    """
    Triggers a standard password reset email for a user.
    Uses dj_rest_auth/allauth infrastructure.
    """

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    @extend_schema(request=None, responses={204: None})
    def post(self, request, pk, *args, **kwargs):
        from dj_rest_auth.forms import AllAuthPasswordResetForm

        try:
            user = User.objects.get(pk=pk)

            # We simulate a reset request as if the user requested it
            # This ensures they get the standard, secure email.
            form = AllAuthPasswordResetForm(data={"email": user.email})
            if form.is_valid():
                form.save(request)

                log_audit(
                    user,
                    AuditLog.Action.SYSTEM,
                    user=request.user,
                    change_set={"action": "password_reset_triggered"},
                )

                return Response(status=status.HTTP_204_NO_CONTENT)

            return Response({"detail": "Failed to generate reset link."}, status=status.HTTP_400_BAD_REQUEST)

        except User.DoesNotExist:
            return Response({"detail": "User not found"}, status=status.HTTP_404_NOT_FOUND)


class UserImpersonationTokenAPIView(APIView):
    """
    Directly impersonate a specific user ID.
    Reuses the ImpersonationToken handshake system.
    """

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    @extend_schema(request=None, responses={200: OpenApiTypes.OBJECT})
    def post(self, request, pk, *args, **kwargs):
        try:
            target_user = User.objects.get(pk=pk)

            # Create the Magic Token
            impersonation = ImpersonationToken.objects.create(
                admin_user=request.user,
                target_user=target_user,
            )

            impersonation_url = f"{settings.FRONTEND_URL}/auth/impersonate?token={impersonation.token}"

            return Response(
                {
                    "message": f"Impersonation URL generated for {target_user.email}.",
                    "impersonation_url": impersonation_url,
                    "expires_at": impersonation.expires_at,
                },
                status=status.HTTP_200_OK,
            )

        except User.DoesNotExist:
            return Response({"detail": "User not found"}, status=status.HTTP_404_NOT_FOUND)


class UserPasswordChangeRequirementAPIView(APIView):
    """
    Toggle the 'must_change_password' flag for a user.
    """

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    @extend_schema(request=None, responses={200: UserSerializer})
    def post(self, request, pk, *args, **kwargs):
        try:
            user = User.objects.get(pk=pk)
            user.must_change_password = not user.must_change_password
            user.save()

            log_audit(
                user,
                AuditLog.Action.SYSTEM,
                user=request.user,
                change_set={"must_change_password": user.must_change_password},
            )

            return Response(UserSerializer(user).data, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return Response({"detail": "User not found"}, status=status.HTTP_404_NOT_FOUND)


class UserChangeRoleAPIView(APIView):
    """
    Change a user's role globally.
    STRICT SECURITY: Locked to Superusers only.
    """

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    @extend_schema(request=OpenApiTypes.OBJECT, responses={200: UserSerializer})
    def patch(self, request, pk, *args, **kwargs):
        # 1. Strict Superuser Check
        if not request.user.is_superuser:
            return Response(
                {"detail": "Unauthorized. Only a Superuser can perform role migrations."},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            user = User.objects.get(pk=pk)
            new_role = request.data.get("role")

            if not new_role or new_role.lower() not in [r.lower() for r, _ in UserRole.choices]:
                return Response(
                    {"detail": f"Invalid role. Choices are: {[r for r, _ in UserRole.choices]}"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            old_role = user.role
            user.role = new_role.lower()
            user.save()

            log_audit(
                user,
                AuditLog.Action.SYSTEM,
                user=request.user,
                change_set={"role": {"from": old_role, "to": user.role}},
            )

            return Response(UserSerializer(user).data, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return Response({"detail": "User not found"}, status=status.HTTP_404_NOT_FOUND)


class UserRevokeSessionsAPIView(APIView):
    """
    Full account revocation: blacklists all active JWT sessions AND deactivates the user account.
    - Blacklisting tokens forces immediate logout across all active devices.
    - Setting is_active=False prevents any new logins until an admin re-activates the account.
    Self-revocation is blocked to prevent accidental lockout.
    """

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    @extend_schema(request=None, responses={200: UserSerializer})
    def delete(self, request, pk, *args, **kwargs):
        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
        from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

        try:
            user = User.objects.get(pk=pk)

            # Prevent admins from revoking their own account
            if user == request.user:
                return Response(
                    {"detail": "You cannot revoke your own account."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # --- Step 1: Blacklist all outstanding JWT tokens ---
            tokens = OutstandingToken.objects.filter(user=user)
            revoked_count = 0
            for token in tokens:
                _, created = BlacklistedToken.objects.get_or_create(token=token)
                if created:
                    revoked_count += 1

            # --- Step 2: Deactivate the account to block new logins ---
            was_active = user.is_active
            user.is_active = False
            user.save(update_fields=["is_active"])

            log_audit(
                user,
                AuditLog.Action.SYSTEM,
                user=request.user,
                change_set={
                    "action": "account_revocation",
                    "sessions_revoked": revoked_count,
                    "is_active": {"from": was_active, "to": False},
                },
            )

            return Response(UserSerializer(user).data, status=status.HTTP_200_OK)

        except User.DoesNotExist:
            return Response({"detail": "User not found"}, status=status.HTTP_404_NOT_FOUND)


class UserExportCSVAPIView(APIView):
    """
    Exports the user list to CSV format using a streaming response.
    Supports the same filtering as the GlobalUserListAPIView.
    """

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    @extend_schema(responses={200: OpenApiTypes.BINARY})
    def get(self, request, *args, **kwargs):
        import csv

        from django.http import StreamingHttpResponse

        class Echo:
            """An object that implements just the write method of the file-like interface."""

            def write(self, value):
                return value

        def get_user_data():
            # Use the same logic as the list view for consistency
            queryset = User.objects.all().select_related("tenant").order_by("-date_joined")

            # Apply filters
            role = request.query_params.get("role")
            if role:
                queryset = queryset.filter(role=role.lower())

            is_active = request.query_params.get("is_active")
            if is_active is not None:
                queryset = queryset.filter(is_active=is_active.lower() == "true")

            tenant_id = request.query_params.get("tenant_id")
            if tenant_id:
                queryset = queryset.filter(tenant_id=tenant_id)

            header = ["ID", "Email", "Name", "Role", "Tenant", "Is Active", "Is Verified", "Joined Date", "Last Login"]
            yield header

            # Stream users in chunks
            for user in queryset.iterator(chunk_size=1000):
                yield [
                    str(user.id),
                    user.email,
                    user.name,
                    user.role.upper() if user.role else "USER",
                    user.tenant.name if user.tenant else "Platform",
                    "Yes" if user.is_active else "No",
                    "Yes" if user.is_verified else "No",
                    user.date_joined.strftime("%Y-%m-%d %H:%M:%S") if user.date_joined else "N/A",
                    user.last_login.strftime("%Y-%m-%d %H:%M:%S") if user.last_login else "Never",
                ]

        pseudo_buffer = Echo()
        writer = csv.writer(pseudo_buffer)
        response = StreamingHttpResponse(
            (writer.writerow(row) for row in get_user_data()),
            content_type="text/csv",
        )
        response["Content-Disposition"] = 'attachment; filename="biashara_users_export.csv"'

        log_audit(
            request.user,
            AuditLog.Action.SYSTEM,
            user=request.user,
            change_set={"action": "user_export_csv", "filters": request.query_params},
        )

        return response
