import logging
import time
import psutil
from celery import shared_task
from django.db import connection
from apps.core.models import SystemMetric

logger = logging.getLogger(__name__)

@shared_task(name="apps.core.tasks.collect_system_metrics")
def collect_system_metrics():
    """
    Background task to record real-world system utilization metrics.
    """
    try:
        # CPU: Interval of 1s provides a more accurate reading than 0s
        cpu_percent = psutil.cpu_percent(interval=1)
        
        # Memory
        memory_percent = psutil.virtual_memory().percent
        
        # Database Latency (ms) - Simple Ping
        start_time = time.time()
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        latency_ms = int((time.time() - start_time) * 1000)
        
        # Save to DB
        SystemMetric.objects.create(
            cpu_percent=cpu_percent,
            memory_percent=memory_percent,
            latency_ms=latency_ms
        )
        
        logger.info(f"System metrics collected: CPU {cpu_percent}%, Mem {memory_percent}%, Latency {latency_ms}ms")
    except Exception as e:
        logger.error(f"Failed to collect system metrics: {str(e)}")
