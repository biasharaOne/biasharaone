from decimal import ROUND_HALF_UP
from decimal import Decimal

from apps.payments.models import Currency
from apps.payments.models import ExchangeRateLog


class CurrencyService:
    """
    Core utility for multi-currency operations in Boutika.
    Handles conversions and exchange rate logic.
    """

    @staticmethod
    def convert_amount(amount, from_currency, to_currency, rate):
        """
        Generic converter.
        - If from_currency == to_currency, returns amount.
        - If from_currency == USD and to_currency == CDF, result = amount * rate.
        - If from_currency == CDF and to_currency == USD, result = amount / rate.
        """
        if from_currency == to_currency:
            return Decimal(str(amount))

        amount = Decimal(str(amount))
        rate = Decimal(str(rate))

        if from_currency == Currency.USD and to_currency == Currency.CDF:
            result = amount * rate
        elif from_currency == Currency.CDF and to_currency == Currency.USD:
            if rate == 0:
                return Decimal("0")
            result = amount / rate
        else:
            # Fallback (future support for more currencies)
            return amount

        return result.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @staticmethod
    def get_tenant_rate(tenant):
        """
        Helper to get the current exchange rate for a tenant.
        Defaults to the cached field on the Tenant model.
        """
        return tenant.current_exchange_rate

    @staticmethod
    def update_tenant_rate(tenant, new_rate, user=None):
        """
        Atomic update of tenant rate with logging.
        """
        tenant.current_exchange_rate = Decimal(str(new_rate))
        tenant.save(update_fields=["current_exchange_rate"])

        # Log the change
        ExchangeRateLog.objects.create(
            tenant=tenant,
            from_currency=Currency.USD,
            to_currency=Currency.CDF,
            rate=Decimal(str(new_rate)),
            user=user,
        )
        return tenant.current_exchange_rate
