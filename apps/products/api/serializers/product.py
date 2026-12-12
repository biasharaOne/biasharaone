from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from rest_framework import serializers

from apps.inventory.models import Stock
from apps.inventory.models import StockMovement
from apps.inventory.models import Warehouse
from apps.payments.services.currency_service import CurrencyService
from apps.products.models import Product
from apps.products.models import ProductImage
from apps.products.models import ProductVariant


class ProductImageSerializer(serializers.ModelSerializer):
    """
    Serializer for product images with placeholder URL support.
    """

    url = serializers.CharField(source="image_url", read_only=True)

    class Meta:  # type: ignore
        model = ProductImage
        fields = ["id", "image", "url", "alt_text", "is_feature", "order"]


class ProductVariantSerializer(serializers.ModelSerializer):
    """
    Detailed variant serializer including attribute values and specific pricing.
    total_stock is a computed field that aggregates quantity from inventory.Stock.
    """

    id = serializers.UUIDField(required=False)
    images = ProductImageSerializer(many=True, read_only=True)
    product_id = serializers.ReadOnlyField(source="product.id")
    product_name = serializers.ReadOnlyField(source="product.name")
    category_name = serializers.ReadOnlyField(source="product.category.name")
    stock_quantity = serializers.DecimalField(
        max_digits=12,
        decimal_places=3,
        required=False,
        default=Decimal("0"),
        write_only=True,
    )
    total_stock = serializers.SerializerMethodField()

    class Meta:  # type: ignore
        model = ProductVariant
        fields: list[str] = [
            "id",
            "product",
            "product_id",
            "product_name",
            "category_name",
            "sku",
            "barcode",
            "price",
            "price_currency",
            "compare_at_price",
            "cost_price",
            "cost_price_currency",
            "unit_of_measure",
            "weight",
            "attributes",
            "images",
            "is_active",
            "total_stock",
            "stock_quantity",
        ]
        extra_kwargs = {
            "product": {"required": False, "read_only": True},
        }

    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Mirror total_stock into stock_quantity so both frontend contracts are satisfied
        total = self.get_total_stock(instance)
        data["total_stock"] = total
        data["stock_quantity"] = total
        return data

    def validate(self, attrs):
        request = self.context.get("request")
        if request and hasattr(request, "tenant") and request.tenant:
            tenant = request.tenant

            # Enforce explicit exchange rate in tenant.settings.exchange_rates for selling currency
            price_curr = attrs.get("price_currency")
            if price_curr and not CurrencyService.has_configured_rate(tenant, price_curr):
                raise serializers.ValidationError(
                    {
                        "price_currency": (
                            f"No exchange rate configured for {price_curr}. "
                            "Please configure its exchange rate in Financial Settings first."
                        )
                    }
                )

            # Enforce explicit exchange rate in tenant.settings.exchange_rates for cost currency
            cost_price = attrs.get("cost_price")
            cost_curr = attrs.get("cost_price_currency")
            if cost_price and cost_price > 0 and cost_curr and not CurrencyService.has_configured_rate(tenant, cost_curr):
                raise serializers.ValidationError(
                    {
                        "cost_price_currency": (
                            f"No exchange rate configured for {cost_curr}. "
                            "Please configure its exchange rate in Financial Settings first."
                        )
                    }
                )

            # Enforce per-tenant SKU & non-empty barcode uniqueness for standalone variant calls
            # (Nested ProductSerializer.validate handles payload-wide checks including variant id exclusion.)
            if not self.parent:
                sku = (attrs.get("sku") or "").strip()
                barcode = (attrs.get("barcode") or "").strip()
                exclude_pk = self.instance.pk if self.instance else None

                if sku:
                    sku_qs = ProductVariant.objects.filter(product__tenant=tenant, sku=sku)
                    if exclude_pk:
                        sku_qs = sku_qs.exclude(pk=exclude_pk)
                    if sku_qs.exists():
                        raise serializers.ValidationError(
                            {"sku": f"A product with SKU '{sku}' already exists."}
                        )

                if barcode:
                    bc_qs = ProductVariant.objects.filter(product__tenant=tenant, barcode=barcode)
                    if exclude_pk:
                        bc_qs = bc_qs.exclude(pk=exclude_pk)
                    if bc_qs.exists():
                        raise serializers.ValidationError(
                            {"barcode": f"A product with barcode '{barcode}' already exists."}
                        )

        return super().validate(attrs)

    def get_total_stock(self, obj: ProductVariant) -> int:
        """
        Aggregate quantity across all warehouses from inventory.Stock.
        Returns 0 if no stock records exist for this variant.
        """
        total = obj.stocks.aggregate(total=Sum("quantity"))["total"]
        return int(total) if total is not None else 0


class ProductSerializer(serializers.ModelSerializer):
    """
    The main product blueprint serializer.
    Nests variants and categories for a complete representation.
    """

    variants = ProductVariantSerializer(many=True, required=False)
    images = ProductImageSerializer(many=True, read_only=True)
    category_name = serializers.ReadOnlyField(source="category.name")

    class Meta:  # type: ignore
        model = Product
        fields = [
            "id",
            "category",
            "category_name",
            "name",
            "slug",
            "description",
            "brand",
            "is_active",
            "variants",
            "images",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "slug", "created_at", "updated_at"]

    def validate(self, attrs):
        request = self.context.get("request")
        tenant = getattr(request, "tenant", None) if request else None
        if not tenant and self.instance:
            tenant = self.instance.tenant

        variants_data = attrs.get("variants")
        if tenant and variants_data:
            seen_skus: set[str] = set()
            seen_barcodes: set[str] = set()

            for v_data in variants_data:
                v_id = v_data.get("id")
                sku = (v_data.get("sku") or "").strip()
                barcode = (v_data.get("barcode") or "").strip()

                if sku:
                    if sku in seen_skus:
                        raise serializers.ValidationError(
                            {"variants": f"Duplicate SKU '{sku}' in request."}
                        )
                    seen_skus.add(sku)

                    sku_qs = ProductVariant.objects.filter(product__tenant=tenant, sku=sku)
                    if v_id:
                        sku_qs = sku_qs.exclude(pk=v_id)
                    if sku_qs.exists():
                        raise serializers.ValidationError(
                            {"variants": f"A product with SKU '{sku}' already exists."}
                        )

                if barcode:
                    if barcode in seen_barcodes:
                        raise serializers.ValidationError(
                            {"variants": f"Duplicate barcode '{barcode}' in request."}
                        )
                    seen_barcodes.add(barcode)

                    bc_qs = ProductVariant.objects.filter(product__tenant=tenant, barcode=barcode)
                    if v_id:
                        bc_qs = bc_qs.exclude(pk=v_id)
                    if bc_qs.exists():
                        raise serializers.ValidationError(
                            {"variants": f"A product with barcode '{barcode}' already exists."}
                        )

        return super().validate(attrs)

    @transaction.atomic
    def create(self, validated_data):
        request = self.context.get("request")
        user = request.user if request and hasattr(request, "user") and request.user.is_authenticated else None
        tenant = getattr(request, "tenant", None) if request else None

        variants_data = validated_data.pop("variants", [])
        product = Product.objects.create(**validated_data)
        if not tenant:
            tenant = product.tenant

        base_currency = getattr(tenant, "base_currency", "CDF") or "CDF"

        for variant_data in variants_data:
            variant_data.pop("id", None)
            stock_qty = variant_data.pop("stock_quantity", Decimal("0")) or Decimal("0")
            variant_data.setdefault("price_currency", base_currency)
            variant_data.setdefault("cost_price_currency", base_currency)
            variant = ProductVariant.objects.create(product=product, **variant_data)

            # Ensure default active warehouse exists for the tenant
            warehouse = Warehouse.objects.filter(tenant=tenant, is_active=True).first()
            if not warehouse:
                warehouse, _ = Warehouse.objects.get_or_create(
                    tenant=tenant,
                    code="MAIN",
                    defaults={"name": "Main Store", "is_active": True},
                )

            # Record initial inventory stock snapshot
            Stock.objects.create(
                tenant=tenant,
                warehouse=warehouse,
                variant=variant,
                quantity=Decimal(str(stock_qty)),
            )

            # Record immutable stock movement receipt if initial quantity is positive
            if Decimal(str(stock_qty)) > 0:
                StockMovement.objects.create(
                    tenant=tenant,
                    variant=variant,
                    to_warehouse=warehouse,
                    quantity=Decimal(str(stock_qty)),
                    unit_cost=variant.cost_price,
                    currency=variant.cost_price_currency or base_currency,
                    type=StockMovement.MovementType.RECEIPT,
                    user=user,
                    reference="Initial Stock",
                    metadata={"source": "product_creation"},
                )

        return product

    @transaction.atomic
    def update(self, instance, validated_data):
        request = self.context.get("request")
        user = request.user if request and hasattr(request, "user") and request.user.is_authenticated else None
        tenant = getattr(request, "tenant", None) or instance.tenant
        base_currency = getattr(tenant, "base_currency", "CDF") or "CDF"

        variants_data = validated_data.pop("variants", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if variants_data is not None:
            # We assume frontend sends the full list of variants to keep
            # Existing variants not in the list will be deleted
            existing_variants = {v.id: v for v in instance.variants.all()}
            incoming_ids = [v.get("id") for v in variants_data if v.get("id") is not None]

            # Delete removed variants (and soft-delete their stock snapshots)
            for variant_id, variant in existing_variants.items():
                if variant_id not in incoming_ids:
                    for stock_row in variant.stocks.all():
                        stock_row.delete()
                    variant.delete()

            # Create or update variants
            for variant_data in variants_data:
                variant_id = variant_data.pop("id", None)
                stock_qty = variant_data.pop("stock_quantity", None)

                if variant_id and variant_id in existing_variants:
                    variant = existing_variants[variant_id]
                    for attr, value in variant_data.items():
                        setattr(variant, attr, value)
                    variant.save()

                    if stock_qty is not None:
                        warehouse = Warehouse.objects.filter(tenant=tenant, is_active=True).first()
                        if not warehouse:
                            warehouse, _ = Warehouse.objects.get_or_create(
                                tenant=tenant,
                                code="MAIN",
                                defaults={"name": "Main Store", "is_active": True},
                            )
                        stock, created = Stock.objects.get_or_create(
                            tenant=tenant,
                            warehouse=warehouse,
                            variant=variant,
                            defaults={"quantity": Decimal(str(stock_qty))},
                        )
                        target_qty = Decimal(str(stock_qty))
                        if not created and stock.quantity != target_qty:
                            diff = target_qty - stock.quantity
                            stock.quantity = target_qty
                            stock.save()
                            StockMovement.objects.create(
                                tenant=tenant,
                                variant=variant,
                                from_warehouse=warehouse if diff < 0 else None,
                                to_warehouse=warehouse if diff > 0 else None,
                                quantity=abs(diff),
                                unit_cost=variant.cost_price,
                                currency=variant.cost_price_currency or base_currency,
                                type=StockMovement.MovementType.ADJUSTMENT,
                                user=user,
                                reference="Product Stock Edit",
                                metadata={"source": "product_dialog"},
                            )
                else:
                    variant_data.setdefault("price_currency", base_currency)
                    variant_data.setdefault("cost_price_currency", base_currency)
                    variant = ProductVariant.objects.create(product=instance, **variant_data)
                    warehouse = Warehouse.objects.filter(tenant=tenant, is_active=True).first()
                    if not warehouse:
                        warehouse, _ = Warehouse.objects.get_or_create(
                            tenant=tenant,
                            code="MAIN",
                            defaults={"name": "Main Store", "is_active": True},
                        )
                    target_qty = Decimal(str(stock_qty or 0))
                    Stock.objects.create(
                        tenant=tenant,
                        warehouse=warehouse,
                        variant=variant,
                        quantity=target_qty,
                    )
                    if target_qty > 0:
                        StockMovement.objects.create(
                            tenant=tenant,
                            variant=variant,
                            to_warehouse=warehouse,
                            quantity=target_qty,
                            unit_cost=variant.cost_price,
                            currency=variant.cost_price_currency or base_currency,
                            type=StockMovement.MovementType.RECEIPT,
                            user=user,
                            reference="Initial Stock",
                            metadata={"source": "product_creation"},
                        )

        return instance
