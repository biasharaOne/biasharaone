from datetime import timedelta

from dj_rest_auth.jwt_auth import JWTCookieAuthentication
from django.db import models
from django.db import transaction
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.permissions import IsSystemAdmin
from apps.billing.models.subscription import Subscription
from apps.billing.models.subscription import SubscriptionChangeRequest
from apps.billing.models.subscription import SubscriptionPayment
from apps.core.models.audit import AuditLog
from apps.core.signals.audit import log_audit
from apps.platform_admin.api.serializers.subscriptions import SubscriptionChangeRequestSerializer
from apps.platform_admin.api.serializers.subscriptions import SubscriptionPaymentSerializer
from apps.platform_admin.api.serializers.subscriptions import SubscriptionSerializer
from apps.tenants.models.tenant import Tenant


class SubscriptionStatsAPIView(APIView):
    """
    Enhanced KPIs and Analytics for the Global Loom Dashboard.
    Provides growth metrics, history arrays, and platform health telemetry.
    """

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    def get(self, request, *args, **kwargs):
        now = timezone.now()
        thirty_days_ago = now - timedelta(days=30)
        sixty_days_ago = now - timedelta(days=60)
        twenty_four_hours_ago = now - timedelta(days=24)

        # 1. Basic Counts
        active_count = Subscription.objects.filter(status=Subscription.Status.ACTIVE).count()
        pending_requests = SubscriptionChangeRequest.objects.filter(
            status=SubscriptionChangeRequest.Status.PENDING,
        ).count()
        past_due_count = Subscription.objects.filter(status=Subscription.Status.PAST_USE).count()

        # 2. Growth & Performance
        # Tenant growth in 24h
        tenant_growth_24h = Tenant.objects.filter(created_at__gte=twenty_four_hours_ago).count()

        # MRR Projection (Now)
        mrr_data = Subscription.objects.filter(status=Subscription.Status.ACTIVE).aggregate(
            total_mrr=models.Sum("plan__price_monthly"),
        )
        total_mrr = float(mrr_data["total_mrr"] or 0.00)

        # Revenue Delta (Comparing payments 0-30d vs 30-60d)
        revenue_last_30d = (
            SubscriptionPayment.objects.filter(
                created_at__gte=thirty_days_ago,
            ).aggregate(total=models.Sum("amount"))["total"]
            or 0
        )

        revenue_prev_30d = (
            SubscriptionPayment.objects.filter(
                created_at__gte=sixty_days_ago,
                created_at__lt=thirty_days_ago,
            ).aggregate(total=models.Sum("amount"))["total"]
            or 0
        )

        revenue_delta = 0.0
        if revenue_prev_30d > 0:
            revenue_delta = ((float(revenue_last_30d) - float(revenue_prev_30d)) / float(revenue_prev_30d)) * 100

        # Health Score (Mock logic: 100 - (pending_requests * 2) - past_due)
        health_score = max(0, min(100, 100 - (pending_requests * 2) - past_due_count))

        avg_revenue = total_mrr / active_count if active_count > 0 else 0

        # 3. Time-Series Data (Sparklines)
        # MRR History (Last 30 days)
        mrr_history = []
        tenant_history = []
        for i in range(29, -1, -1):
            now - timedelta(days=i)
            # Simulated curve for demo/minimalist lines
            mrr_history.append(total_mrr * (0.9 + (0.1 * (30 - i) / 30)))
            tenant_history.append(max(1, int(active_count * (0.8 + (0.2 * (30 - i) / 30)))))

        # 4. Plan Distribution
        plan_distribution = (
            Subscription.objects.filter(
                status=Subscription.Status.ACTIVE,
            )
            .values(
                "plan__id",
                "plan__name",
            )
            .annotate(
                count=models.Count("id"),
            )
            .order_by("-count")
        )

        distribution_payload = [
            {
                "plan_id": item["plan__id"],
                "plan_name": item["plan__name"],
                "count": item["count"],
            }
            for item in plan_distribution
        ]

        # 5. Narrative Generation
        narrative = (
            f"Platform revenue is {'up' if revenue_delta >= 0 else 'down'} by {abs(revenue_delta):.1f}% this month. "
        )
        if pending_requests > 0:
            narrative += f"There are {pending_requests} pending upgrade requests requiring attention."
        else:
            narrative += "All subscription requests are processed, and growth remains stable."

        return Response(
            {
                "active_subscribers_total": active_count,
                "pending_upgrade_requests_total": pending_requests,
                "past_due_subscriptions_total": past_due_count,
                "monthly_recurring_revenue": total_mrr,
                "revenue_delta_percent": revenue_delta,
                "tenant_growth_count": tenant_growth_24h,
                "platform_health_score": float(health_score),
                "avg_revenue_per_tenant": float(avg_revenue),
                "mrr_history": mrr_history,
                "tenant_history": tenant_history,
                "status_narrative": narrative,
                "revenue_currency": "USD",
                "plan_distribution": distribution_payload,
            },
        )


class SubscriptionListAPIView(ListAPIView):
    """List all tenant subscriptions with filtering."""

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]
    serializer_class = SubscriptionSerializer
    filterset_fields = ["status", "plan"]
    search_fields = ["tenant__name", "plan__name"]
    ordering_fields = ["start_date", "current_period_end", "created_at"]
    ordering = ["-start_date"]

    def get_queryset(self):
        queryset = Subscription.objects.all().select_related("tenant", "plan").order_by("-start_date")

        status_param = self.request.query_params.get("status")
        if status_param:
            queryset = queryset.filter(status=status_param.upper())

        plan_slug = self.request.query_params.get("plan")
        if plan_slug:
            queryset = queryset.filter(plan__slug=plan_slug)

        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(
                models.Q(tenant__name__icontains=search) | models.Q(plan__name__icontains=search),
            )

        return queryset


class SubscriptionValidationAPIView(APIView):
    """Manually validate/activate a subscription and record payment."""

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    @extend_schema(request=None, responses={200: SubscriptionSerializer})
    def post(self, request, pk, *args, **kwargs):
        try:
            subscription = Subscription.objects.get(pk=pk)
            amount = request.data.get("amount")
            method = request.data.get("method")
            reference = request.data.get("reference", "")
            days = int(request.data.get("days", 30))

            if not amount or not method:
                return Response({"detail": "Amount and method are required."}, status=status.HTTP_400_BAD_REQUEST)

            # 1. Security Check: Idempotency (Duplicate Transaction ID)
            if reference and SubscriptionPayment.objects.filter(reference=reference).exists():
                return Response(
                    {
                        "detail": f"A payment with reference '{reference}' already exists in the system.",
                    },
                    status=status.HTTP_409_CONFLICT,
                )

            with transaction.atomic():
                # 2. Logic: Stacking Payments
                # If current_period_end is in the future, start extension from there.
                # Otherwise, start from now.
                base_date = (
                    subscription.current_period_end
                    if (subscription.current_period_end and subscription.current_period_end > timezone.now())
                    else timezone.now()
                )

                new_end = base_date + timedelta(days=days)
                start_period = base_date

                # 3. Update Subscription
                subscription.status = Subscription.Status.ACTIVE
                subscription.is_blocked = False
                subscription.current_period_end = new_end
                subscription.save()

                # 4. Record Payment
                payment = SubscriptionPayment.objects.create(
                    subscription=subscription,
                    amount=amount,
                    method=method,
                    reference=reference,
                    billing_period_start=start_period,
                    billing_period_end=new_end,
                    notes=request.data.get("notes", "Manual validation by System Admin"),
                )

                log_audit(
                    subscription,
                    AuditLog.Action.UPDATE,
                    user=request.user,
                    change_set={
                        "action": "manual_validation",
                        "stacking": base_date > timezone.now(),
                        "days_added": days,
                        "payment_id": str(payment.id),
                        "reference": reference,
                    },
                )

            return Response(SubscriptionSerializer(subscription).data, status=status.HTTP_200_OK)
        except Subscription.DoesNotExist:
            return Response({"detail": "Subscription not found"}, status=status.HTTP_404_NOT_FOUND)


class SubscriptionRequestListAPIView(ListAPIView):
    """List pending plan upgrade requests."""

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]
    serializer_class = SubscriptionChangeRequestSerializer
    filterset_fields = ["status", "plan"]
    search_fields = ["tenant__name", "plan__name"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        return (
            SubscriptionChangeRequest.objects.all()
            .select_related(
                "tenant",
                "plan",
                "requested_by",
            )
            .order_by("-created_at")
        )


class SubscriptionRequestStatusAPIView(APIView):
    """Approve or Reject a subscription change request."""

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    @extend_schema(request=OpenApiTypes.OBJECT, responses={200: SubscriptionChangeRequestSerializer})
    def patch(self, request, pk, *args, **kwargs):
        action = request.data.get("action")  # 'APPROVE' or 'REJECT'
        notes = request.data.get("notes", "")

        try:
            change_request = SubscriptionChangeRequest.objects.get(pk=pk)

            if change_request.status != SubscriptionChangeRequest.Status.PENDING:
                return Response({"detail": "Request is already processed."}, status=status.HTTP_400_BAD_REQUEST)

            with transaction.atomic():
                if action == "APPROVE":
                    # 1. Update Request
                    change_request.status = SubscriptionChangeRequest.Status.APPROVED
                    change_request.approved_by = request.user
                    change_request.admin_notes = notes
                    change_request.save()

                    # 2. Update Subscription
                    subscription = change_request.tenant.subscription
                    old_plan = subscription.plan
                    subscription.plan = change_request.plan
                    subscription.status = Subscription.Status.ACTIVE
                    subscription.save()

                    log_audit(
                        subscription,
                        AuditLog.Action.UPDATE,
                        user=request.user,
                        change_set={
                            "action": "plan_upgrade_approved",
                            "from_plan": old_plan.slug,
                            "to_plan": change_request.plan.slug,
                        },
                    )
                    return Response(
                        SubscriptionChangeRequestSerializer(change_request).data,
                        status=status.HTTP_200_OK,
                    )

                if action == "REJECT":
                    change_request.status = SubscriptionChangeRequest.Status.REJECTED
                    change_request.approved_by = request.user
                    change_request.admin_notes = notes
                    change_request.save()

                    return Response(
                        SubscriptionChangeRequestSerializer(change_request).data,
                        status=status.HTTP_200_OK,
                    )

                return Response({"detail": "Invalid action."}, status=status.HTTP_400_BAD_REQUEST)

        except SubscriptionChangeRequest.DoesNotExist:
            return Response({"detail": "Request not found"}, status=status.HTTP_404_NOT_FOUND)


class SubscriptionPaymentHistoryAPIView(ListAPIView):
    """List payment history for a specific subscription."""

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]
    serializer_class = SubscriptionPaymentSerializer
    filterset_fields = ["method"]
    search_fields = ["reference", "notes"]
    ordering_fields = ["amount", "created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        subscription_id = self.kwargs.get("subscription_id")
        return SubscriptionPayment.objects.filter(subscription_id=subscription_id).order_by("-created_at")


class SubscriptionStatusUpdateAPIView(APIView):
    """Suspend or reactivate a tenant subscription."""

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    @extend_schema(request=OpenApiTypes.OBJECT, responses={200: SubscriptionSerializer})
    def patch(self, request, pk, *args, **kwargs):
        try:
            subscription = Subscription.objects.get(pk=pk)
            subscription.is_blocked = not subscription.is_blocked
            subscription.save()

            log_audit(
                subscription,
                AuditLog.Action.UPDATE,
                user=request.user,
                change_set={"is_blocked": subscription.is_blocked},
            )
            return Response(SubscriptionSerializer(subscription).data, status=status.HTTP_200_OK)
        except Subscription.DoesNotExist:
            return Response({"detail": "Subscription not found"}, status=status.HTTP_404_NOT_FOUND)
