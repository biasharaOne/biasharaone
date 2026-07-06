# Page Specification: System Health & Infrastructure Diagnostics

## Objective
Provide the Superuser with a real-time, comprehensive pulse-check of the Biashara platform's core backend infrastructure. This page acts as the first line of defense for monitoring platform stability, identifying service degradation, and ensuring all underlying databases and caches are operating nominally.

## Key Features
* **Global Status Indicator**: A prominent, immediate visual cue for the overall platform health.
* **Service Dependency Breakdown**: Granular status cards for each critical infrastructure component (PostgreSQL Database, Redis Server, Django Cache Layer).
* **Auto-Polling Mechanism**: Background fetching to keep the dashboard live without manual refreshes.
* **Graceful Error Handling**: The frontend must anticipate non-200 HTTP status codes, as the API is designed to return HTTP `503 Service Unavailable` when components are degraded.

---

## 1. API Integration Details

The backend implements a lightweight, fast health check endpoint that tests connectivity to essential services.

* **Endpoint**: `/api/v1/health/`
* **Method**: `GET`
* **Authentication**: Open (`AllowAny` permission). This is accessible without a token, allowing external uptime monitors (like UptimeRobot) to use it, but the Admin Dashboard should still fetch it to display real-time statuses.

### 1.1 Expected Responses & State Management

**Scenario A: System is Fully Operational**
* **HTTP Status**: `200 OK`
* **Payload**:
```json
{
  "status": "healthy",
  "checks": {
    "database": "up",
    "redis": "up",
    "cache": "up"
  }
}
```

**Scenario B: System is Degraded (Partial or Full Outage)**
* **HTTP Status**: `503 Service Unavailable`
* **Payload**:
```json
{
  "status": "degraded",
  "checks": {
    "database": "up",
    "redis": "down",
    "cache": "down"
  }
}
```
> [!WARNING]
> **Frontend Implementation Note**: The frontend HTTP client (e.g., Axios or React Query) will likely throw an error or reject the promise when encountering a `503` status. The frontend team *must* catch this exception, parse the JSON payload from the error response, and render the specific degraded services rather than showing a generic "Network Error" screen or throwing a fatal crash.

---

## 2. UI/UX & Design Recommendations

To create a premium, confidence-inspiring experience for the System Admin, the frontend should implement the following design patterns:

### 2.1 The Global Status Banner
* Place a large, high-visibility banner at the top of the page.
* **Healthy State**:
  * **Visuals**: Vibrant Emerald/Green background with a pulsing dot indicator (micro-animation).
  * **Copy**: "All Systems Operational" or "Platform is Healthy".
* **Degraded State**:
  * **Visuals**: Amber/Red background with a warning icon (e.g., Triangle Alert).
  * **Copy**: "Service Degradation Detected" or "Platform is Degraded".

### 2.2 Infrastructure Component Grid
Display the individual `checks` from the API payload in a responsive grid of "Status Cards". Each card should represent a node:

1. **Database Node (PostgreSQL)**
   * **Icon**: `Database` or `Server`
   * **Description**: Primary relational data store.
2. **Redis Node (Direct Connection)**
   * **Icon**: `Zap` or `Activity`
   * **Description**: In-memory data structure store for message brokering and fast caching.
3. **Cache Layer (Django Interface)**
   * **Icon**: `Layers` or `MemoryStick`
   * **Description**: Application-level caching interface.

**Card States:**
* **"up"**: Display a solid green checkmark (`CheckCircle`) and a "Connected" or "Operational" label.
* **"down"**: Display a red cross (`XCircle`) and a "Disconnected" or "Failing" label, with a subtle red border around the card to draw the eye.

### 2.3 Interactive Behaviors
* **Live Auto-Refresh**: Implement a background polling interval (e.g., every 30 seconds) using React Query. Ensure the polling does not cause UI flickering (maintain previous data while fetching).
* **Manual Refresh Button**: Provide a button with a `RefreshCw` icon that spins when fetching is active, allowing the admin to force a check immediately.
* **Timestamp**: Display a small "Last updated: [Time]" text snippet near the refresh button to confirm to the user that the data is current.
