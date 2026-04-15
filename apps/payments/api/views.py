from rest_framework import decorators
from rest_framework import status
from rest_framework import viewsets
from rest_framework.response import Response

from apps.core.api.mixins import CapabilityPermissionMixin
from apps.core.api.views import TenantScopedViewSet
from apps.payments.models import Currency
from apps.payments.models import ExchangeRateLog
from apps.payments.models import Payment
from apps.payments.services.currency_service import CurrencyService

from .serializers import CurrencySerializer
from .serializers import ExchangeRateLogSerializer
from .serializers import ExchangeRateUpdateSerializer
from .serializers import PaymentSerializer


class CurrencyViewSet(viewsets.ViewSet):
    serializer_class = CurrencySerializer
    """
    Read-only list of supported currencies.
    """

    def list(self, request, *args, **kwargs):
        currencies = [{"code": c[0], "name": c[1]} for c in Currency.choices]
        return Response(CurrencySerializer(currencies, many=True).data)


class ExchangeRateViewSet(TenantScopedViewSet):
    """
    Manage tenant exchange rates and view history.
    """

    serializer_class = ExchangeRateLogSerializer
    queryset = ExchangeRateLog.objects.all()

    @decorators.action(detail=False, methods=["get"])
    def current(self, request, *args, **kwargs):
        """
        Get the current USD -> CDF rate for the tenant.
        """
        rate = CurrencyService.get_tenant_rate(request.tenant)
        return Response({"usd_to_cdf": rate})

    @decorators.action(detail=False, methods=["post"])
    def update_rate(self, request, *args, **kwargs):
        """
        Update the current exchange rate and log it.
        """
        serializer = ExchangeRateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        new_rate = serializer.validated_data["rate"]
        updated_rate = CurrencyService.update_tenant_rate(
            tenant=request.tenant,
            new_rate=new_rate,
            user=request.user,
        )

        return Response({"usd_to_cdf": updated_rate}, status=status.HTTP_200_OK)


class PaymentViewSet(CapabilityPermissionMixin, TenantScopedViewSet, viewsets.ReadOnlyModelViewSet):
    """
    Centralized payment ledger.
    Currently Read-only as payments are created via services (Sales, Debt).
    """

    serializer_class = PaymentSerializer
    queryset = Payment.objects.all().select_related("sale", "customer", "user")

    capability_map = {
        "list": "payments.view",
        "retrieve": "payments.view",
    }
