from django.utils.decorators import method_decorator
from rest_framework import serializers
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.access.permissions import HasCapabilityPermission
from apps.access.permissions import IsSystemAdmin
from apps.core.cache import boutika_cache_page
from apps.reports.services.backup_service import TenantBackupService
from apps.reports.services.dashboard_service import DashboardService
from apps.reports.services.export_service import ExportService
from apps.reports.services.platform_service import PlatformDashboardService

from .serializers import DashboardResponseSerializer


class ExportSerializer(serializers.Serializer):
    """Placeholder for export endpoints."""


class DashboardViewSet(viewsets.ViewSet):
    queryset = (
        DashboardResponseSerializer.Meta.model.objects.none() if hasattr(DashboardResponseSerializer, "Meta") else None
    )
    """
    Endpoints for retrieving aggregated business intelligence data.
    """

    permission_classes = [HasCapabilityPermission("reports.view")]  # type: ignore[list-item]
    serializer_class = DashboardResponseSerializer

    @method_decorator(boutika_cache_page(60 * 15))  # 15 mins
    def list(self, request, *args, **kwargs):
        """
        Main entry point for dashboard data. Returns all summary widgets.
        """
        tenant = request.user.tenant
        data = DashboardService.get_summary_metrics(tenant)

        # Add distribution and chart data to the main response
        data["distribution"] = DashboardService.get_sales_distribution(tenant)
        data["performance_chart"] = DashboardService.get_recent_performance_chart(tenant)

        return Response(
            {
                "success": True,
                "data": data,
            },
        )

    @action(detail=False, methods=["get"])
    @method_decorator(boutika_cache_page(60 * 15))
    def summary(self, request, *args, **kwargs):
        """
        High-level KPI summaries only.
        """
        tenant = request.user.tenant
        data = DashboardService.get_summary_metrics(tenant)
        return Response(
            {
                "success": True,
                "data": data,
            },
        )

    @action(detail=False, methods=["get"])
    @method_decorator(boutika_cache_page(60 * 15))
    def distribution(self, request, *args, **kwargs):
        """
        Payment method distribution only.
        """
        tenant = request.user.tenant
        data = DashboardService.get_sales_distribution(tenant)
        return Response(
            {
                "success": True,
                "data": data,
            },
        )

    @action(detail=False, methods=["get"])
    @method_decorator(boutika_cache_page(60 * 15))
    def chart(self, request, *args, **kwargs):
        """
        Recent performance chart only.
        """
        tenant = request.user.tenant
        days = int(request.query_params.get("days", 7))
        data = DashboardService.get_recent_performance_chart(tenant, days=days)
        return Response(
            {
                "success": True,
                "data": data,
            },
        )

    @action(detail=False, methods=["get"], permission_classes=[HasCapabilityPermission("reports.inventory.view")])
    @method_decorator(boutika_cache_page(60 * 15))
    def inventory(self, request, *args, **kwargs):
        """
        Deep inventory analytics.
        """
        tenant = request.user.tenant
        data = DashboardService.get_inventory_analytics(tenant)
        return Response(
            {
                "success": True,
                "data": data,
            },
        )

    @action(detail=False, methods=["get"], permission_classes=[HasCapabilityPermission("reports.financials.view")])
    @method_decorator(boutika_cache_page(60 * 15))
    def financials(self, request, *args, **kwargs):
        """
        Deep financial and debt analytics.
        """
        tenant = request.user.tenant
        data = DashboardService.get_financial_intelligence(tenant)
        return Response(
            {
                "success": True,
                "data": data,
            },
        )


class ExportViewSet(viewsets.ViewSet):
    serializer_class = ExportSerializer
    """
    Endpoints for exporting platform data to CSV.
    """

    permission_classes = [HasCapabilityPermission("reports.export.view")]  # type: ignore[list-item]

    @action(detail=False, methods=["get"])
    def inventory(self, request, *args, **kwargs):
        """
        Download inventory valuation as CSV.
        """
        tenant = request.user.tenant
        csv_data = ExportService.generate_inventory_csv(tenant)

        response = Response(csv_data, content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="inventory.csv"'
        return response

    @action(detail=False, methods=["get"])
    def debt(self, request, *args, **kwargs):
        """
        Download debt aging report as CSV.
        """
        tenant = request.user.tenant
        csv_data = ExportService.generate_debt_report_csv(tenant)

        response = Response(csv_data, content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="debt_aging.csv"'
        return response

    @action(detail=False, methods=["get"])
    def sales(self, request, *args, **kwargs):
        """
        Download sales log as CSV.
        """
        tenant = request.user.tenant
        csv_data = ExportService.generate_sales_log_csv(tenant)

        response = Response(csv_data, content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="sales_log.csv"'
        return response

    @action(detail=False, methods=["get"])
    def backup(self, request, *args, **kwargs):
        """
        Download a full ZIP backup of all tenant data.
        """
        tenant = request.user.tenant
        zip_data = TenantBackupService.generate_full_tenant_export(tenant)

        from django.http import HttpResponse

        response = HttpResponse(zip_data, content_type="application/zip")
        response["Content-Disposition"] = f'attachment; filename="boutika_backup_{tenant.subdomain}.zip"'
        return response


class PlatformDashboardViewSet(viewsets.ViewSet):
    queryset = (
        DashboardResponseSerializer.Meta.model.objects.none() if hasattr(DashboardResponseSerializer, "Meta") else None
    )
    """
    Administration-only endpoints for platform-wide metrics.
    """

    permission_classes = [IsSystemAdmin]
    serializer_class = DashboardResponseSerializer

    @method_decorator(boutika_cache_page(60 * 60))  # 60 mins
    def list(self, request, *args, **kwargs):
        """
        Global platform health metrics.
        """
        data = PlatformDashboardService.get_platform_summary()
        data["top_tenants"] = PlatformDashboardService.get_top_performing_tenants()

        return Response(
            {
                "success": True,
                "data": data,
            },
        )

    @action(detail=False, methods=["get"])
    @method_decorator(boutika_cache_page(60 * 60))
    def summary(self, request, *args, **kwargs):
        """High level platform overview."""
        data = PlatformDashboardService.get_platform_summary()
        return Response(
            {
                "success": True,
                "data": data,
            },
        )

    @action(detail=False, methods=["get"])
    @method_decorator(boutika_cache_page(60 * 60))
    def top_tenants(self, request, *args, **kwargs):
        """Ranked list of best performing shops."""
        limit = int(request.query_params.get("limit", 5))
        data = PlatformDashboardService.get_top_performing_tenants(limit=limit)
        return Response(
            {
                "success": True,
                "data": data,
            },
        )
