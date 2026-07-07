from django.utils.decorators import method_decorator
from drf_spectacular.utils import extend_schema
from rest_framework import decorators
from rest_framework import mixins
from rest_framework import status
from rest_framework import viewsets
from rest_framework.response import Response

from apps.core.api.mixins import CapabilityPermissionMixin
from apps.core.api.views import TenantScopedViewSet
from apps.core.cache import biashara_cache_page
from apps.payments.models import Currency
from apps.payments.models import ExchangeRateLog
from apps.payments.models import Payment
from apps.payments.services.currency_service import CurrencyService

from .serializers import CurrencySerializer
from .serializers import ExchangeRateLogSerializer
from .serializers import ExchangeRateUpdateSerializer
from .serializers import PaymentSerializer


class CurrencyViewSet(viewsets.ViewSet):
    """
    Read-only list of supported currencies.
    """

    serializer_class = CurrencySerializer

    @extend_schema(responses=CurrencySerializer(many=True))
    def list(self, request, *args, **kwargs):
        currencies = [{"code": c[0], "name": c[1]} for c in Currency.choices]
        return Response(CurrencySerializer(currencies, many=True).data)


class ExchangeRateViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, TenantScopedViewSet):
    """
    Manage tenant exchange rates and view history.
    """

    serializer_class = ExchangeRateLogSerializer
    queryset = ExchangeRateLog.objects.all()
    filterset_fields = ["to_currency"]
    search_fields = ["user__name", "user__email"]
    ordering_fields = ["created_at", "rate"]
    ordering = ["-created_at"]

    @method_decorator(biashara_cache_page(60 * 60))  # 1 hour
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @method_decorator(biashara_cache_page(60 * 60))  # 1 hour
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @decorators.action(detail=False, methods=["get", "post"])
    def current(self, request, *args, **kwargs):
        """
        Get or update the current USD -> CDF rate for the tenant.
        """
        if request.method == "GET":
            rate = CurrencyService.get_tenant_rate(request.tenant)
            return Response({"usd_to_cdf": rate})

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
    filterset_fields = ["status", "payment_method", "currency"]
    search_fields = ["reference", "customer__name", "customer__phone_number"]
    ordering_fields = ["amount", "created_at"]
    ordering = ["-created_at"]

    capability_map = {
        "list": "payments.view",
        "retrieve": "payments.view",
    }
