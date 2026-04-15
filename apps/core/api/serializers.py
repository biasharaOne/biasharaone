from rest_framework import serializers


class HealthCheckCheckSerializer(serializers.Serializer):
    database = serializers.CharField()
    redis = serializers.CharField()
    cache = serializers.CharField()


class HealthCheckSerializer(serializers.Serializer):
    status = serializers.CharField()
    checks = HealthCheckCheckSerializer()
