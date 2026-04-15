from rest_framework import serializers


class DashboardMetricsSerializer(serializers.Serializer):
    total_sales = serializers.DecimalField(max_digits=15, decimal_places=2)
    sale_count = serializers.IntegerField()
    average_sale = serializers.DecimalField(max_digits=15, decimal_places=2)
    growth_rate = serializers.FloatField()


class DashboardChartDataSerializer(serializers.Serializer):
    date = serializers.DateField()
    amount = serializers.DecimalField(max_digits=15, decimal_places=2)


class DashboardResponseSerializer(serializers.Serializer):
    success = serializers.BooleanField()
    data = serializers.DictField()  # type: ignore[assignment]
