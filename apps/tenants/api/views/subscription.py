from rest_framework import status
from rest_framework.generics import CreateAPIView, RetrieveAPIView
from rest_framework.response import Response
from dj_rest_auth.jwt_auth import JWTCookieAuthentication
from apps.tenants.api.permissions import IsTenantOwnerOrAdmin
from apps.billing.models.subscription import SubscriptionChangeRequest
from apps.platform_admin.api.serializers.subscriptions import SubscriptionSerializer, SubscriptionChangeRequestSerializer

class SubscriptionUpgradeRequestCreationAPIView(CreateAPIView):
    """Allow Business Owners to submit an upgrade request."""
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsTenantOwnerOrAdmin]
    serializer_class = SubscriptionChangeRequestSerializer

    def perform_create(self, serializer):
        serializer.save(
            tenant=self.request.user.tenant,
            requested_by=self.request.user,
            status=SubscriptionChangeRequest.Status.PENDING
        )

class TenantSubscriptionAPIView(RetrieveAPIView):
    """View current subscription status for the logged-in tenant."""
    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsTenantOwnerOrAdmin]
    serializer_class = SubscriptionSerializer

    def get_object(self):
        tenant = self.request.user.tenant
        return getattr(tenant, 'subscription', None)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if not instance:
            return Response({"detail": "No active subscription found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = self.get_serializer(instance)
        return Response(serializer.data)
