import logging

from allauth.account.forms import default_token_generator
from allauth.account.models import EmailAddress
from allauth.account.utils import user_pk_to_url_str
from django.conf import settings as django_settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.billing.models.subscription import Subscription
from apps.billing.models.subscription import SubscriptionPlan
from apps.core.models.audit import AuditLog
from apps.tenants.models.profile import TenantBusinessProfile
from apps.tenants.models.tenant import Tenant
from apps.users.models import User
from apps.users.models.choices import UserRole

logger = logging.getLogger(__name__)


class AuditLogSerializer(serializers.ModelSerializer):
    """
    Serializer for the AuditLog model, providing a rich forensic view
    with defensive fallbacks for automated system actions.
    """

    actor = serializers.SerializerMethodField()
    target = serializers.SerializerMethodField()
    context = serializers.SerializerMethodField()  # type: ignore[assignment]
    severity = serializers.SerializerMethodField()
    timestamp = serializers.DateTimeField(source="created_at", read_only=True)

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "timestamp",
            "action",
            "severity",
            "actor",
            "target",
            "context",
            "change_set",
        ]
        read_only_fields = fields

    @extend_schema_field(dict)
    def get_context(self, obj):
        """Returns forensic metadata for the request context."""
        return {
            "user_agent": obj.user_agent or "Unknown",
            "ip": obj.ip_address or "Internal",
            "request_id": None,  # Future enhancement
        }

    @extend_schema_field(str)
    def get_severity(self, obj):
        """Maps actions to visual severity levels for the UI."""
        critical_actions = [AuditLog.Action.DELETE, AuditLog.Action.LOGIN_FAILED]
        warning_actions = [AuditLog.Action.RESTORE, AuditLog.Action.SYSTEM]

        if obj.action in critical_actions:
            return "CRITICAL"
        if obj.action in warning_actions:
            return "WARNING"
        return "INFO"

    @extend_schema_field(dict)
    def get_actor(self, obj):
        """Returns the user responsible or a 'System' fallback."""
        if obj.user:
            return {
                "id": str(obj.user.id),
                "email": obj.user.email,
                "name": obj.user.name or obj.user.email,
                "ip": obj.ip_address,
            }
        return {
            "id": "system",
            "email": "system@biashara.io",
            "name": "Automated System",
            "ip": obj.ip_address or "internal",
        }

    @extend_schema_field(dict)
    def get_target(self, obj):
        """Returns the audited object details or a 'Global' fallback."""
        try:
            target_obj = obj.content_object
            if target_obj:
                return {
                    "type": obj.content_type.model,
                    "id": str(obj.object_id),
                    "name": str(target_obj),
                    "display_name": f"{obj.content_type.model.title()}: {target_obj}",
                }
        except Exception:  # noqa: S110
            pass

        # Fallback if target was hard-deleted or is a global event
        return {
            "type": "system",
            "id": "global",
            "name": "Global Platform",
            "display_name": "Global System Event",
        }


class TenantCreateSerializer(serializers.Serializer):
    """
    Serializer for platform-wide organization onboarding.
    Handles atomic creation of Tenant, Admin User, and Subscription.
    """

    name = serializers.CharField(max_length=255)
    subdomain = serializers.SlugField()
    admin_email = serializers.EmailField()
    admin_name = serializers.CharField(max_length=255)
    plan = serializers.CharField(max_length=50)
    base_currency = serializers.CharField(max_length=3, default="USD")

    def validate_subdomain(self, value):
        if Tenant.objects.filter(subdomain=value.lower()).exists():
            raise serializers.ValidationError("This subdomain is already taken.")
        return value.lower()

    def validate_admin_email(self, value):
        if User.objects.filter(email=value.lower()).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value.lower()

    def create(self, validated_data):
        """
        Orchestrates the atomic creation of a new organization.
        Senior-grade implementation ensures that all side-effects (user, profile, subscription)
        happen inside a single transaction or roll back completely.
        """
        try:
            with transaction.atomic():
                # 1. Create Tenant
                tenant = Tenant.objects.create(
                    name=validated_data["name"],
                    subdomain=validated_data["subdomain"].lower(),
                    base_currency=validated_data["base_currency"],
                    is_active=True,
                )

                # 2. Create Initial Owner User
                user = User.objects.create_user(
                    email=validated_data["admin_email"],
                    password=None,
                    tenant=tenant,
                    name=validated_data["admin_name"],
                    role=UserRole.TENANT_OWNER,
                    is_active=True,
                    is_verified=True,
                )

                # 3. Initialize Business Profile
                TenantBusinessProfile.objects.create(
                    tenant=tenant,
                    email=user.email,
                )

                # 4. Initialize Subscription
                plan_slug = validated_data["plan"].lower()
                plan = SubscriptionPlan.objects.filter(slug=plan_slug).first()
                if not plan:
                    plan = SubscriptionPlan.objects.get_or_create(
                        slug="free",
                        defaults={"name": "Free Plan", "price_monthly": 0},
                    )[0]

                Subscription.objects.update_or_create(
                    tenant=tenant,
                    defaults={"plan": plan, "status": Subscription.Status.ACTIVE},
                )

                # 5. Synchronize Allauth Email State
                EmailAddress.objects.update_or_create(
                    user=user,
                    email=user.email,
                    defaults={"primary": True, "verified": True},
                )

                # 6. Trigger Onboarding Notification
                self._send_welcome_invitation(user, tenant)

                return tenant

        except Exception as e:
            logger.exception(f"Failed to onboard organization: {validated_data.get('name')}")
            raise serializers.ValidationError({"detail": f"Onboarding failed: {e!s}"})

    def _send_welcome_invitation(self, user, tenant):
        """Generates and sends the secure password-set invitation."""
        uid = user_pk_to_url_str(user)
        token = default_token_generator.make_token(user)

        request = self.context.get("request")
        locale = "en"
        if request and hasattr(request, "parser_context"):
            locale = request.parser_context.get("kwargs", {}).get("locale", "en")

        reset_url = f"{django_settings.FRONTEND_URL}/{locale}/auth/password/set/confirm/{uid}/{token}"

        subject = f"Welcome to Biashara One! Set up your account for {tenant.name}"
        message = (
            f"Hello {user.name},\n\n"
            f"Biashara One Platform has created an account for your organization: {tenant.name}.\n\n"
            f"To get started and set your password, please click the link below:\n"
            f"{reset_url}\n\n"
            f"Welcome aboard!\n"
            f"The Biashara One Team"
        )

        try:
            send_mail(
                subject,
                message,
                django_settings.DEFAULT_FROM_EMAIL,
                [user.email],
                fail_silently=False,
            )
        except Exception:
            # We don't roll back the whole transaction if only the email fails,
            # but we log it for administrative follow-up.
            logger.exception(f"Failed to send welcome email to {user.email}")


class GlobalTenantSerializer(serializers.ModelSerializer):
    """Minimal tenant representation for the user management dashboard."""

    class Meta:
        model = Tenant
        fields = ["id", "name", "subdomain"]


class GlobalUserSerializer(serializers.ModelSerializer):
    """
    Enhanced user serializer for platform-wide management.
    Includes optimized nested tenant data and login auditing fields.
    """

    tenant = GlobalTenantSerializer(read_only=True)
    role = serializers.SerializerMethodField()
    last_login = serializers.DateTimeField(read_only=True)
    date_joined = serializers.DateTimeField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "name",
            "role",
            "is_active",
            "is_verified",
            "must_change_password",
            "last_login",
            "date_joined",
            "tenant",
        ]
        read_only_fields = fields

    @extend_schema_field(str)
    def get_role(self, obj):
        return obj.role.upper() if obj.role else "USER"


class PlatformEmployeeCreateSerializer(serializers.Serializer):
    """
    Serializer for creating Biashara One Platform employees (Global Staff).
    These users have no tenant and manage the whole platform.
    """

    email = serializers.EmailField()
    name = serializers.CharField(max_length=255)
    role = serializers.ChoiceField(
        choices=[(UserRole.STAFF_MANAGER, "Staff"), (UserRole.ADMIN, "Admin")],
        default=UserRole.STAFF_MANAGER,
    )

    def validate_email(self, value):
        if User.objects.filter(email=value.lower()).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value.lower()

    def create(self, validated_data):
        try:
            with transaction.atomic():
                # Create Global Staff User
                user = User.objects.create_user(
                    email=validated_data["email"],
                    password=None,
                    tenant=None,  # Global
                    name=validated_data["name"],
                    role=validated_data["role"],
                    is_platform_employee=True,
                    is_active=True,
                    is_verified=True,
                    is_staff=True,  # Allow access to Django Admin if needed
                )

                # Synchronize Allauth Email State
                EmailAddress.objects.update_or_create(
                    user=user,
                    email=user.email,
                    defaults={"primary": True, "verified": True},
                )

                # Send welcome invitation
                self._send_employee_invitation(user)

                return user

        except Exception as e:
            logger.exception(f"Failed to create platform employee: {validated_data.get('email')}")
            raise serializers.ValidationError({"detail": f"Creation failed: {e!s}"})

    def _send_employee_invitation(self, user):
        """Generates and sends the secure password-set invitation for employees."""
        # Standard dj-rest-auth encoding: base64 encoded bytes of user PK
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)

        request = self.context.get("request")
        locale = "en"
        if request and hasattr(request, "parser_context"):
            locale = request.parser_context.get("kwargs", {}).get("locale", "en")

        # We use 'password/set' as the frontend path, but it points to the
        # standard password reset confirm logic under the hood.
        reset_url = f"{django_settings.FRONTEND_URL}/{locale}/auth/password/set/confirm/{uid}/{token}"

        subject = "Welcome to the Biashara One Platform Team!"
        message = (
            f"Hello {user.name},\n\n"
            f"You have been added as a Platform Employee at Biashara.\n"
            f"Your role: {user.role.upper()}\n\n"
            f"To set up your administrative account and password, please click the link below:\n"
            f"{reset_url}\n\n"
            f"Welcome to the team!\n"
            f"Biashara Orchestration System"
        )

        try:
            send_mail(
                subject,
                message,
                django_settings.DEFAULT_FROM_EMAIL,
                [user.email],
                fail_silently=False,
            )
        except Exception:
            logger.exception(f"Failed to send employee welcome email to {user.email}")
