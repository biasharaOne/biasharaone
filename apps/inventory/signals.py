from django.db.models.signals import post_save
from django.dispatch import receiver
from decimal import Decimal
from apps.inventory.models import StockMovement
from apps.payments.services.currency_service import CurrencyService
from apps.payments.models import Currency

@receiver(post_save, sender=StockMovement)
def update_variant_cost_on_receipt(sender, instance, created, **kwargs):
    """
    Automatically updates the ProductVariant.cost_price when a RECEIPT movement is recorded.
    Handles currency conversion if the supply cost is in a different currency.
    """
    if created and instance.type == StockMovement.MovementType.RECEIPT and instance.unit_cost:
        variant = instance.variant
        tenant = instance.tenant
        
        supply_cost = instance.unit_cost
        supply_currency = instance.currency
        
        # We target the variant's cost_price_currency
        target_currency = variant.cost_price_currency
        
        if supply_currency != target_currency:
            rate = CurrencyService.get_tenant_rate(tenant)
            supply_cost = CurrencyService.convert_amount(
                amount=supply_cost,
                from_currency=supply_currency,
                to_currency=target_currency,
                rate=rate
            )
            
        # Update the variant cost
        variant.cost_price = supply_cost
        variant.save(update_fields=["cost_price"])
