from decimal import ROUND_HALF_UP
from decimal import Decimal


class CurrencyService:
    """
    Core utility for multi-currency operations in Biashara.
    Handles conversions and exchange rate logic.
    """

    @staticmethod
    def has_configured_rate(tenant, currency) -> bool:
        """
        Returns True only when currency matches tenant.base_currency or has an explicit
        positive rate registered in tenant.settings['exchange_rates'].
        """
        if not currency:
            return True

        base = getattr(tenant, "base_currency", None) or "CDF"
        if currency == base:
            return True

        rates = (tenant.settings or {}).get("exchange_rates", {}) if getattr(tenant, "settings", None) else {}
        rate_val = rates.get(currency)
        try:
            return rate_val is not None and Decimal(str(rate_val)) > 0
        except Exception:
            return False

    @staticmethod
    def get_exchange_rate(tenant, from_currency, to_currency):
        """
        Dynamically calculates the exchange rate from from_currency to to_currency
        using tenant.base_currency and tenant.settings.get('exchange_rates', {}).
        """
        if from_currency == to_currency:
            return Decimal("1.0")

        base = getattr(tenant, "base_currency", None) or "CDF"
        rates = (tenant.settings or {}).get("exchange_rates", {}) if getattr(tenant, "settings", None) else {}

        # Convention: settings['exchange_rates'][secondary] = how many base units equal 1 secondary unit
        # e.g. for base='RWF' and rates={'USD': 2300}: 1 USD = 2300 RWF.
        # If from_currency is base, divide by rate (invert) to get secondary currency.
        if from_currency == base:
            rate_val = rates.get(to_currency)
            if rate_val is not None and Decimal(str(rate_val)) > 0:
                return Decimal("1.0") / Decimal(str(rate_val))
            return Decimal("1.0")

        # If to_currency is base, multiply directly by configured rate.
        if to_currency == base:
            rate_val = rates.get(from_currency)
            if rate_val is not None and Decimal(str(rate_val)) > 0:
                return Decimal(str(rate_val))
            return Decimal("1.0")

        # Cross-rate (e.g. EUR to CDF where USD is base)
        rate_from_to_base = CurrencyService.get_exchange_rate(tenant, from_currency, base)
        rate_base_to_to = CurrencyService.get_exchange_rate(tenant, base, to_currency)
        return rate_from_to_base * rate_base_to_to

    @staticmethod
    def convert_to_base(tenant, amount, from_currency):
        """
        Converts an amount from its source currency into tenant.base_currency.
        """
        if amount is None:
            return Decimal("0.00")

        base = getattr(tenant, "base_currency", None) or "CDF"
        src = from_currency or base
        dec_amount = Decimal(str(amount))
        if src == base:
            return dec_amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        rate = CurrencyService.get_exchange_rate(tenant, src, base)
        return CurrencyService.convert_amount(dec_amount, src, base, rate)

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
