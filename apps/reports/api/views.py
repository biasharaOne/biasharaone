from django.http import HttpResponse
from django.utils.decorators import method_decorator
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response

from apps.access.permissions import HasCapabilityPermission
from apps.access.permissions import IsSystemAdmin
from apps.core.cache import biashara_cache_page
from apps.reports.services.backup_service import TenantBackupService
from apps.reports.services.dashboard_service import DashboardService
from apps.reports.services.export_service import ExportService
from apps.reports.services.platform_service import PlatformDashboardService

from .serializers import DashboardResponseSerializer


class ExportSerializer(serializers.Serializer):
    """Placeholder for export endpoints."""


# --- DASHBOARD API VIEWS ---


class DashboardAPIView(GenericAPIView):
    permission_classes = [HasCapabilityPermission("reports.view")]  # type: ignore[list-item]
    serializer_class = DashboardResponseSerializer

    def get(self, request, *args, **kwargs):
        tenant = request.user.tenant
        days = int(request.query_params.get("days", 7))
        data = DashboardService.get_summary_metrics(tenant)
        data["distribution"] = DashboardService.get_sales_distribution(tenant)
        data["performance_chart"] = DashboardService.get_recent_performance_chart(tenant, days=days)
        return Response(data)


class DashboardSummaryAPIView(GenericAPIView):
    permission_classes = [HasCapabilityPermission("reports.view")]  # type: ignore[list-item]
    serializer_class = DashboardResponseSerializer

    def get(self, request, *args, **kwargs):
        tenant = request.user.tenant
        data = DashboardService.get_summary_metrics(tenant)
        return Response(data)


class DashboardDistributionAPIView(GenericAPIView):
    permission_classes = [HasCapabilityPermission("reports.view")]  # type: ignore[list-item]
    serializer_class = DashboardResponseSerializer

    def get(self, request, *args, **kwargs):
        tenant = request.user.tenant
        data = DashboardService.get_sales_distribution(tenant)
        return Response(data)


class DashboardChartAPIView(GenericAPIView):
    permission_classes = [HasCapabilityPermission("reports.view")]  # type: ignore[list-item]
    serializer_class = DashboardResponseSerializer

    def get(self, request, *args, **kwargs):
        tenant = request.user.tenant
        days = int(request.query_params.get("days", 7))
        data = DashboardService.get_recent_performance_chart(tenant, days=days)
        return Response(data)


class DashboardInventoryAPIView(GenericAPIView):
    permission_classes = [HasCapabilityPermission("reports.inventory.view")]  # type: ignore[list-item]
    serializer_class = DashboardResponseSerializer

    def get(self, request, *args, **kwargs):
        tenant = request.user.tenant
        data = DashboardService.get_inventory_analytics(tenant)
        return Response(data)


class DashboardFinancialsAPIView(GenericAPIView):
    permission_classes = [HasCapabilityPermission("reports.financials.view")]  # type: ignore[list-item]
    serializer_class = DashboardResponseSerializer

    def get(self, request, *args, **kwargs):
        tenant = request.user.tenant
        days = int(request.query_params.get("days", 30))
        data = DashboardService.get_financial_intelligence(tenant, days=days)
        return Response(data)


class DashboardInventoryIntelligenceAPIView(GenericAPIView):
    permission_classes = [HasCapabilityPermission("reports.inventory.view")]  # type: ignore[list-item]
    serializer_class = DashboardResponseSerializer

    def get(self, request, *args, **kwargs):
        tenant = request.user.tenant
        days = int(request.query_params.get("days", 30))
        data = DashboardService.get_inventory_intelligence(tenant, days=days)
        return Response(data)


class DashboardSalesIntelligenceAPIView(GenericAPIView):
    permission_classes = [HasCapabilityPermission("reports.view")]  # type: ignore[list-item]
    serializer_class = DashboardResponseSerializer

    def get(self, request, *args, **kwargs):
        tenant = request.user.tenant
        days = int(request.query_params.get("days", 30))
        data = DashboardService.get_sales_intelligence(tenant, days=days)
        return Response(data)


class DashboardCustomerIntelligenceAPIView(GenericAPIView):
    permission_classes = [HasCapabilityPermission("reports.view")]  # type: ignore[list-item]
    serializer_class = DashboardResponseSerializer

    def get(self, request, *args, **kwargs):
        tenant = request.user.tenant
        days = int(request.query_params.get("days", 30))
        data = DashboardService.get_customer_intelligence(tenant, days=days)
        return Response(data)


class DashboardStaffIntelligenceAPIView(GenericAPIView):
    permission_classes = [HasCapabilityPermission("reports.view")]  # type: ignore[list-item]
    serializer_class = DashboardResponseSerializer

    def get(self, request, *args, **kwargs):
        tenant = request.user.tenant
        days = int(request.query_params.get("days", 30))
        data = DashboardService.get_staff_intelligence(tenant, days=days)
        return Response(data)


class DashboardHomeAPIView(GenericAPIView):
    permission_classes = [HasCapabilityPermission("reports.view")]  # type: ignore[list-item]
    serializer_class = DashboardResponseSerializer

    def get(self, request, *args, **kwargs):
        tenant = request.user.tenant
        data = DashboardService.get_home_summary(tenant)
        return Response(data)


class DashboardPosZReportAPIView(GenericAPIView):
    permission_classes = [HasCapabilityPermission("reports.view")]  # type: ignore[list-item]
    serializer_class = DashboardResponseSerializer

    def get(self, request, *args, **kwargs):
        from datetime import date

        tenant = request.user.tenant
        raw_date = request.query_params.get("date")
        target_date = None
        if raw_date:
            try:
                target_date = date.fromisoformat(raw_date)
            except ValueError:
                target_date = None
        data = DashboardService.get_pos_z_report(tenant, target_date=target_date)
        return Response(data)


# --- EXPORT API VIEWS ---


class ExportInventoryAPIView(GenericAPIView):
    serializer_class = ExportSerializer
    permission_classes = [HasCapabilityPermission("reports.export.view")]  # type: ignore[list-item]

    @extend_schema(responses={200: OpenApiTypes.BINARY})
    def get(self, request, *args, **kwargs):
        tenant = request.user.tenant
        csv_data = ExportService.generate_inventory_csv(tenant)
        response = Response(csv_data, content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="inventory.csv"'
        return response


class ExportDebtAPIView(GenericAPIView):
    serializer_class = ExportSerializer
    permission_classes = [HasCapabilityPermission("reports.export.view")]  # type: ignore[list-item]

    @extend_schema(responses={200: OpenApiTypes.BINARY})
    def get(self, request, *args, **kwargs):
        tenant = request.user.tenant
        csv_data = ExportService.generate_debt_report_csv(tenant)
        response = Response(csv_data, content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="debt_aging.csv"'
        return response


class ExportSalesAPIView(GenericAPIView):
    serializer_class = ExportSerializer
    permission_classes = [HasCapabilityPermission("reports.export.view")]  # type: ignore[list-item]

    @extend_schema(responses={200: OpenApiTypes.BINARY})
    def get(self, request, *args, **kwargs):
        tenant = request.user.tenant
        csv_data = ExportService.generate_sales_log_csv(tenant)
        response = Response(csv_data, content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="sales_log.csv"'
        return response


class ExportBackupAPIView(GenericAPIView):
    serializer_class = ExportSerializer
    permission_classes = [HasCapabilityPermission("reports.export.view")]  # type: ignore[list-item]

    @extend_schema(responses={200: OpenApiTypes.BINARY})
    def get(self, request, *args, **kwargs):
        tenant = request.user.tenant
        zip_data = TenantBackupService.generate_full_tenant_export(tenant)
        response = HttpResponse(zip_data, content_type="application/zip")
        response["Content-Disposition"] = f'attachment; filename="biashara_backup_{tenant.subdomain}.zip"'
        return response


# --- PLATFORM ADMIN DASHBOARD API VIEWS ---


class PlatformDashboardAPIView(GenericAPIView):
    permission_classes = [IsSystemAdmin]
    serializer_class = DashboardResponseSerializer

    @method_decorator(biashara_cache_page(60 * 60))
    def get(self, request, *args, **kwargs):
        data = PlatformDashboardService.get_platform_summary()
        data["top_tenants"] = PlatformDashboardService.get_top_performing_tenants()
        return Response(data)


class PlatformDashboardSummaryAPIView(GenericAPIView):
    permission_classes = [IsSystemAdmin]
    serializer_class = DashboardResponseSerializer

    @method_decorator(biashara_cache_page(60 * 60))
    def get(self, request, *args, **kwargs):
        data = PlatformDashboardService.get_platform_summary()
        return Response(data)


class PlatformDashboardTopTenantsAPIView(GenericAPIView):
    permission_classes = [IsSystemAdmin]
    serializer_class = DashboardResponseSerializer

    @method_decorator(biashara_cache_page(60 * 60))
    def get(self, request, *args, **kwargs):
        limit = int(request.query_params.get("limit", 5))
        data = PlatformDashboardService.get_top_performing_tenants(limit=limit)
        return Response(data)
