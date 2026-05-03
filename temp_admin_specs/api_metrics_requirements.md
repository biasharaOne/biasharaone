# API Requirement: System Metrics Timeseries Endpoint

## Objective
To provide the Superuser dashboard with historical telemetry data for real-time visualization of system health. This allows administrators to spot memory leaks, analyze latency spikes, and monitor infrastructure stability over time using animated timeseries charts.

## Current Limitation
The existing `/api/v1/health/` endpoint only returns a boolean snapshot of the system's current state (e.g., "up" or "down"). It does not provide historical context. The frontend is currently using mock data to populate the System Metrics charts.

---

## Requested Endpoint Specification

* **Endpoint**: `/api/v1/health/metrics/`
* **Method**: `GET`
* **Authentication**: Requires Superuser Authentication (unlike the public `/health/` check).
* **Query Parameters (Optional but Recommended)**:
  * `hours`: Integer. Number of hours of historical data to retrieve (default: `24`).
  * `interval`: String. Data bucketing interval (e.g., `1h`, `15m`, `5m`).

### Expected Payload Structure

The frontend expects an array of data points ordered chronologically (oldest to newest).

**HTTP Status**: `200 OK`
**Payload**:
```json
{
  "data": [
    {
      "time": "2026-04-30T10:00:00Z",
      "latency": 45,        // API response time in milliseconds
      "memory": 52.4,       // Overall memory utilization percentage (0-100)
      "cpu": 15.2           // Overall CPU utilization percentage (0-100) - Optional
    },
    {
      "time": "2026-04-30T11:00:00Z",
      "latency": 48,
      "memory": 52.8,
      "cpu": 18.5
    },
    // ... more data points up to the current time
  ]
}
```

## Data Definitions
1. **`time`**: ISO 8601 formatted timestamp representing the bucket.
2. **`latency`**: The average request latency across the system during that time bucket (in milliseconds).
3. **`memory`**: The percentage of memory used on the primary application servers/containers.
4. **`cpu`** *(Optional)*: CPU utilization percentage.

## Frontend Usage
The frontend `MetricsCharts.tsx` uses `recharts` to render an Area Chart. Once this endpoint is available, the frontend team will update `src/hooks/useSystemHealth.ts` to fetch and map this data directly into the chart, replacing the current `generateMockData()` function.
