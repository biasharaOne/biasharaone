from dj_rest_auth.jwt_auth import JWTCookieAuthentication
from django.db import models
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import permissions
from rest_framework import status
from rest_framework.generics import ListCreateAPIView
from rest_framework.generics import RetrieveUpdateDestroyAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.permissions import IsOwner
from apps.access.permissions import IsSystemAdmin
from apps.billing.models.subscription import Subscription
from apps.billing.models.subscription import SubscriptionPlan
from apps.core.models.audit import AuditLog
from apps.core.signals.audit import log_audit
from apps.platform_admin.api.serializers.plans import SubscriptionPlanSerializer


class SubscriptionPlanListCreateAPIView(ListCreateAPIView):
    """
    List all subscription plans or create a new one.
    """

    authentication_classes = [JWTCookieAuthentication]

    def get_permissions(self):
        if self.request.method == "GET":
            return [(IsSystemAdmin | IsOwner)()]
        return [IsSystemAdmin()]

    serializer_class = SubscriptionPlanSerializer
    filterset_fields = ["is_active", "is_public", "is_deleted"]
    search_fields = ["name", "slug", "description"]
    ordering_fields = ["name", "price_monthly", "price_yearly", "created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        # Default to all objects for System Admins
        if self.request.user.is_authenticated and self.request.user.is_system_admin():
            queryset = SubscriptionPlan.all_objects.all()
        else:
            # Business Owners only see active, public plans
            queryset = SubscriptionPlan.objects.filter(is_active=True, is_public=True)

        is_active = self.request.query_params.get("is_active")
        if is_active is not None and is_active.lower() != "all":
            queryset = queryset.filter(is_active=is_active.lower() == "true")

        is_deleted = self.request.query_params.get("is_deleted")
        if is_deleted is not None:
            if is_deleted.lower() != "all":
                queryset = queryset.filter(is_deleted=is_deleted.lower() == "true")
            # If 'all', we don't apply any is_deleted filter
        else:
            # Default to showing non-deleted plans unless explicitly requested
            queryset = queryset.filter(is_deleted=False)

        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(
                models.Q(name__icontains=search) | models.Q(slug__icontains=search),
            )

        return queryset

    def perform_create(self, serializer):
        plan = serializer.save()
        log_audit(
            plan,
            AuditLog.Action.CREATE,
            user=self.request.user,
            change_set=serializer.validated_data,
        )


class SubscriptionPlanDetailAPIView(RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a specific subscription plan.
    """

    authentication_classes = [JWTCookieAuthentication]

    def get_permissions(self):
        if self.request.method in permissions.SAFE_METHODS:
            return [(IsSystemAdmin | IsOwner)()]
        return [IsSystemAdmin()]

    serializer_class = SubscriptionPlanSerializer

    def get_queryset(self):
        # Allow System Admins to see even deleted plans in detail
        if self.request.user.is_authenticated and self.request.user.is_system_admin():
            return SubscriptionPlan.all_objects.all()
        # Owners can only see active public plans
        return SubscriptionPlan.objects.filter(is_active=True, is_public=True)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()

        # Check if slug is being changed
        new_slug = request.data.get("slug")
        if new_slug and new_slug.lower() != instance.slug.lower():
            # Check for active subscriptions
            active_count = instance.subscriptions.filter(status=Subscription.Status.ACTIVE).count()
            if active_count > 0:
                return Response(
                    {"detail": "Cannot change the slug of a plan with active subscriptions."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)

        old_data = self.get_serializer(instance).data
        self.perform_update(serializer)

        log_audit(
            instance,
            AuditLog.Action.UPDATE,
            user=request.user,
            change_set={"before": old_data, "after": serializer.validated_data},
        )

        return Response(serializer.data)

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.delete()  # This triggers SoftDeleteModel.delete()

        log_audit(
            instance,
            AuditLog.Action.DELETE,
            user=self.request.user,
            change_set={"action": "soft_delete", "is_active": False},
        )


class SubscriptionPlanRestorationAPIView(APIView):
    """
    Restore a soft-deleted subscription plan.
    """

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    @extend_schema(request=None, responses={200: OpenApiTypes.OBJECT})
    def post(self, request, pk, *args, **kwargs):
        try:
            # We must use all_objects to find a deleted plan
            plan = SubscriptionPlan.all_objects.get(pk=pk)
            if not plan.is_deleted:
                return Response({"detail": "Plan is already active."}, status=status.HTTP_400_BAD_REQUEST)

            plan.restore()
            plan.is_active = True  # Also reactivate it for UI
            plan.save()

            log_audit(plan, AuditLog.Action.RESTORE, user=request.user)

            return Response(SubscriptionPlanSerializer(plan).data, status=status.HTTP_200_OK)
        except SubscriptionPlan.DoesNotExist:
            return Response({"detail": "Plan not found"}, status=status.HTTP_404_NOT_FOUND)
