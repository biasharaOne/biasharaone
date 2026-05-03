# API Integration Guide: System Metrics Endpoint

## Objective
This document outlines the usage of the newly implemented backend endpoint designed to power the historical system telemetry charts on the System Administration Dashboard.

The frontend team can now remove the `generateMockData()` hook and transition to live data fetched from the backend. Note that while the backend currently generates dynamic, deterministic mock values (since a full telemetry suite isn't installed), the API structure is locked in for production.

---

## Endpoint Details

* **URL**: `/api/v1/health/metrics/`
* **Method**: `GET`
* **Authentication Required**: Yes (Must be authenticated via JWT Cookies and have `IsSystemAdmin` privileges).

### Query Parameters

The endpoint accepts optional query parameters to control the data bucket timeline.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `hours` | Integer | `24` | Total number of hours of historical data to retrieve. Max is 1000 data points. |
| `interval` | String | `"1h"` | The bucketing interval for data points. Accepts `h` (hours) or `m` (minutes). E.g., `1h`, `15m`, `5m`. |

**Example Request:**
`GET /api/v1/health/metrics/?hours=12&interval=30m`

---

## Response Payload

The endpoint returns an HTTP `200 OK` with a JSON payload containing a single `data` array. The array is sorted chronologically (oldest to newest).

```json
{
  "data": [
    {
      "time": "2026-04-30T10:00:00+00:00",
      "latency": 45,
      "memory": 40.5,
      "cpu": 15.2
    },
    {
      "time": "2026-04-30T10:30:00+00:00",
      "latency": 48,
      "memory": 41.2,
      "cpu": 18.5
    }
    // ... continues to the current time
  ]
}
```

### Data Dictionary
* `time`: ISO 8601 formatted timestamp representing the point in time for the bucket.
* `latency`: The average request latency across the system (in milliseconds).
* `memory`: The percentage of memory used by the application servers (0-100%).
* `cpu`: The CPU utilization percentage (0-100%).

---

## Frontend Integration Steps

1. **Remove Mock Data Generator**: Inside `src/hooks/useSystemHealth.ts`, remove the manual array generation function.
2. **Setup Data Fetcher**: Use `axios` or `fetch` configured to include credentials so the JWT cookie is sent along with the request.
3. **React Query Configuration**: If using React Query, set a `refetchInterval` (e.g., `15000` or `30000` ms) to keep the chart animated and live-updating for the superuser.
4. **Pass to Recharts**: The returned `data` array perfectly matches the required structure for `recharts`. You can pass it directly to your `<AreaChart data={data}>` component. Use the `XAxis` formatter to parse the `time` string into localized hours/minutes.
