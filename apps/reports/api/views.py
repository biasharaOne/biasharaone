from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from rest_framework.decorators import action
from django.http import FileResponse
from apps.reports.services.dashboard_service import DashboardService
from apps.reports.services.export_service import ExportService
from apps.access.permissions import HasCapabilityPermission

class DashboardViewSet(viewsets.ViewSet):
    """
    Endpoints for retrieving aggregated business intelligence data.
    """
    permission_classes = [HasCapabilityPermission("reports.view")]

    def list(self, request, *args, **kwargs):
        """
        Main entry point for dashboard data. Returns all summary widgets.
        """
        tenant = request.user.tenant
        data = DashboardService.get_summary_metrics(tenant)
        
        # Add distribution and chart data to the main response
        data["distribution"] = DashboardService.get_sales_distribution(tenant)
        data["performance_chart"] = DashboardService.get_recent_performance_chart(tenant)
        
        return Response({
            "success": True,
            "data": data
        })

    @action(detail=False, methods=["get"])
    def summary(self, request, *args, **kwargs):
        """
        High-level KPI summaries only.
        """
        tenant = request.user.tenant
        data = DashboardService.get_summary_metrics(tenant)
        return Response({
            "success": True,
            "data": data
        })

    @action(detail=False, methods=["get"])
    def distribution(self, request, *args, **kwargs):
        """
        Payment method distribution only.
        """
        tenant = request.user.tenant
        data = DashboardService.get_sales_distribution(tenant)
        return Response({
            "success": True,
            "data": data
        })

    @action(detail=False, methods=["get"])
    def chart(self, request, *args, **kwargs):
        """
        Recent performance chart only.
        """
        tenant = request.user.tenant
        days = int(request.query_params.get("days", 7))
        data = DashboardService.get_recent_performance_chart(tenant, days=days)
        return Response({
            "success": True,
            "data": data
        })

    @action(detail=False, methods=["get"], permission_classes=[HasCapabilityPermission("reports.inventory.view")])
    def inventory(self, request, *args, **kwargs):
        """
        Deep inventory analytics.
        """
        tenant = request.user.tenant
        data = DashboardService.get_inventory_analytics(tenant)
        return Response({
            "success": True,
            "data": data
        })

    @action(detail=False, methods=["get"], permission_classes=[HasCapabilityPermission("reports.financials.view")])
    def financials(self, request, *args, **kwargs):
        """
        Deep financial and debt analytics.
        """
        tenant = request.user.tenant
        data = DashboardService.get_financial_intelligence(tenant)
        return Response({
            "success": True,
            "data": data
        })

class ExportViewSet(viewsets.ViewSet):
    """
    Endpoints for exporting platform data to CSV.
    """
    permission_classes = [HasCapabilityPermission("reports.export.view")]

    @action(detail=False, methods=["get"])
    def inventory(self, request, *args, **kwargs):
        """
        Download inventory valuation as CSV.
        """
        tenant = request.user.tenant
        csv_data = ExportService.generate_inventory_csv(tenant)
        
        response = Response(csv_data, content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename="inventory.csv"'
        return response

    @action(detail=False, methods=["get"])
    def debt(self, request, *args, **kwargs):
        """
        Download debt aging report as CSV.
        """
        tenant = request.user.tenant
        csv_data = ExportService.generate_debt_report_csv(tenant)
        
        response = Response(csv_data, content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename="debt_aging.csv"'
        return response

    @action(detail=False, methods=["get"])
    def sales(self, request, *args, **kwargs):
        """
        Download sales log as CSV.
        """
        tenant = request.user.tenant
        csv_data = ExportService.generate_sales_log_csv(tenant)
        
        response = Response(csv_data, content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename="sales_log.csv"'
        return response
