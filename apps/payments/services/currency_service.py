from decimal import ROUND_HALF_UP
from decimal import Decimal

from apps.payments.models import Currency
from apps.payments.models import ExchangeRateLog


class CurrencyService:
    """
    Core utility for multi-currency operations in Biashara.
    Handles conversions and exchange rate logic.
    """

    @staticmethod
    def get_exchange_rate(tenant, from_currency, to_currency):
        """
        Dynamically calculates the exchange rate from from_currency to to_currency
        using tenant.base_currency and tenant.settings.get('exchange_rates', {}).
        """
        if from_currency == to_currency:
            return Decimal("1.0")

        base = tenant.base_currency or "USD"
        rates = tenant.settings.get("exchange_rates", {})

        # If from_currency is base, look up to_currency
        if from_currency == base:
            # Fallback to legacy column if not in JSON for CDF
            if to_currency == "CDF" and "CDF" not in rates:
                return tenant.current_exchange_rate
            rate_val = rates.get(to_currency)
            return Decimal(str(rate_val)) if rate_val else Decimal("1.0")
        
        # If to_currency is base, look up from_currency and invert
        if to_currency == base:
            if from_currency == "CDF" and "CDF" not in rates:
                legacy_rate = tenant.current_exchange_rate
                return Decimal("1.0") / legacy_rate if legacy_rate else Decimal("1.0")
            rate_val = rates.get(from_currency)
            return Decimal("1.0") / Decimal(str(rate_val)) if rate_val else Decimal("1.0")
        
        # Cross-rate (e.g. EUR to CDF where USD is base)
        rate_from_to_base = CurrencyService.get_exchange_rate(tenant, from_currency, base)
        rate_base_to_to = CurrencyService.get_exchange_rate(tenant, base, to_currency)
        return rate_from_to_base * rate_base_to_to

    @staticmethod
    def convert_amount(amount, from_currency, to_currency, rate):
        """
        Generic converter. Result = amount * rate.
        We rely on `get_exchange_rate` to provide the correct multiplier rate.
        """
        if from_currency == to_currency:
            return Decimal(str(amount))

        amount = Decimal(str(amount))
        rate = Decimal(str(rate))
        
        result = amount * rate
        return result.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @staticmethod
    def get_tenant_rate(tenant):
        """Deprecated: Use get_exchange_rate instead."""
        return tenant.current_exchange_rate

    @staticmethod
    def update_tenant_rate(tenant, new_rate, user=None):
        """Deprecated: update settings JSON instead."""
        pass
