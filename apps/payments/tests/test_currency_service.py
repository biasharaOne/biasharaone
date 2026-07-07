from decimal import Decimal

from apps.payments.models import Currency
from apps.payments.services.currency_service import CurrencyService


def test_currency_conversion_usd_to_cdf():
    # 1 USD = 2500 CDF
    rate = Decimal("2500")
    amount = Decimal("10")

    result = CurrencyService.convert_amount(
        amount=amount,
        from_currency=Currency.USD,
        to_currency=Currency.CDF,
        rate=rate,
    )

    assert result == Decimal("25000.00")


def test_currency_conversion_cdf_to_usd():
    # 25000 CDF / 2500 = 10 USD
    rate = Decimal("1") / Decimal("2500")
    amount = Decimal("25000")

    result = CurrencyService.convert_amount(
        amount=amount,
        from_currency=Currency.CDF,
        to_currency=Currency.USD,
        rate=rate,
    )

    assert result == Decimal("10.00")


def test_same_currency_no_conversion():
    amount = Decimal("100.50")
    result = CurrencyService.convert_amount(
        amount=amount,
        from_currency=Currency.USD,
        to_currency=Currency.USD,
        rate=Decimal("2500"),
    )
    assert result == amount


def test_rounding_logic():
    # 10,000 CDF / 2800 rate = 3.5714... -> Should be 3.57
    rate = Decimal("1") / Decimal("2800")
    amount = Decimal("10000")

    result = CurrencyService.convert_amount(
        amount=amount,
        from_currency=Currency.CDF,
        to_currency=Currency.USD,
        rate=rate,
    )

    assert result == Decimal("3.57")
