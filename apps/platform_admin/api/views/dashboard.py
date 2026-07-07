from dj_rest_auth.jwt_auth import JWTCookieAuthentication
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.permissions import IsSystemAdmin
from apps.billing.models.subscription import SubscriptionChangeRequest
from apps.billing.models.subscription import SubscriptionPayment
from apps.tenants.models.tenant import Tenant


class PlatformPulseAPIView(APIView):
    """
    Unified system event stream with priority ranking (P0, P1, P2).
    Aggregates upgrades, alerts, and revenue events.
    """

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]

    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    def get(self, request, *args, **kwargs):
        pulse_events = []

        # 1. Fetch Pending Upgrade Requests (P1)
        upgrades = SubscriptionChangeRequest.objects.filter(
            status=SubscriptionChangeRequest.Status.PENDING,
        ).select_related("tenant", "plan")[:10]

        for req in upgrades:
            pulse_events.append(
                {
                    "id": str(req.id),
                    "priority": "P1",
                    "source": req.tenant.name,
                    "event_type": "UPGRADE",
                    "message": f"Requested upgrade to {req.plan.name}",
                    "timestamp": req.created_at,
                },
            )

        # 2. Fetch Recent Large Payments (P2 / P1 if very large)
        recent_payments = SubscriptionPayment.objects.select_related("subscription__tenant").order_by("-created_at")[
            :10
        ]
        for pay in recent_payments:
            priority = "P1" if pay.amount > 500 else "P2"
            pulse_events.append(
                {
                    "id": str(pay.id),
                    "priority": priority,
                    "source": pay.subscription.tenant.name,
                    "event_type": "REVENUE",
                    "message": f"Payment of {pay.amount} {pay.currency} validated",
                    "timestamp": pay.created_at,
                },
            )

        # 3. Fetch New Tenant Signups (P2)
        new_tenants = Tenant.objects.order_by("-created_at")[:5]
        for tenant in new_tenants:
            pulse_events.append(
                {
                    "id": str(tenant.id),
                    "priority": "P2",
                    "source": "SYSTEM",
                    "event_type": "TENANT",
                    "message": f"New organization created: {tenant.name}",
                    "timestamp": tenant.created_at,
                },
            )

        # 4. Critical Audit Logs (P0) - Mocking some for now or filtering AuditLog
        # In a real scenario, we would filter AuditLog for specific critical actions

        # Sort by timestamp descending
        pulse_events.sort(key=lambda x: str(x["timestamp"]), reverse=True)

        return Response(
            {
                "pulse_events": pulse_events[:20],
            },
        )
