# file: app/monitoring/metrics.py

from fastapi import APIRouter, Request, Response
from prometheus_client import Counter, Gauge, Histogram, generate_latest, CONTENT_TYPE_LATEST

# --- HTTP Metrics ---
http_requests_total = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["path", "method", "status"]
)

# --- WebSocket Metrics ---
ws_clients = Gauge(
    "ws_clients",
    "Active WebSocket clients",
    ["broker"]
)

broadcast_total = Counter(
    "broadcast_total",
    "Broadcast messages sent",
    ["broker"]
)

send_user_total = Counter(
    "send_user_total",
    "Messages sent to user",
    ["user_id"]
)

tick_latency_seconds = Histogram(
    "tick_latency_seconds",
    "Tick processing latency (seconds)",
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1)
)

# --- Connection Pool Metrics ---
pool_connections = Gauge(
    "pool_connections",
    "Number of active connections per broker",
    ["broker"]
)

pool_symbols_total = Gauge(
    "pool_symbols_total",
    "Total number of subscribed symbols per broker",
    ["broker"]
)

pool_timeouts_total = Counter(
    "pool_timeouts_total",
    "Total number of timeouts in connection pool",
    ["broker"]
)

pool_failures_total = Counter(
    "pool_failures_total",
    "Total number of failures in connection pool",
    ["broker"]
)

pool_reconnects_total = Counter(
    "pool_reconnects_total",
    "Total reconnect attempts per broker",
    ["broker"]
)

# --- Router ---
metrics_router = APIRouter()

@metrics_router.get("/api/metrics")
def metrics():
    """Expose Prometheus metrics."""
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

# --- Middleware ---
def init_metrics(app):
    @app.middleware("http")
    async def prom_middleware(request: Request, call_next):
        resp = await call_next(request)
        http_requests_total.labels(
            request.url.path,
            request.method,
            str(resp.status_code)
        ).inc()
        return resp

# --- Helper: Sync Pool Stats ---
_last_timeouts = {}
_last_failures = {}

def update_pool_metrics(pool):
    stats = pool.get_stats()
    broker = stats["broker"]

    # Gauges
    pool_connections.labels(broker=broker).set(stats["connections"])
    pool_symbols_total.labels(broker=broker).set(stats["total_symbols"])
    ws_clients.labels(broker=broker).set(stats["connections"])

    # Counters (increment only)
    prev_timeouts = _last_timeouts.get(broker, 0)
    prev_failures = _last_failures.get(broker, 0)

    if stats["timeouts"] > prev_timeouts:
        pool_timeouts_total.labels(broker=broker).inc(stats["timeouts"] - prev_timeouts)
        _last_timeouts[broker] = stats["timeouts"]

    if stats["failures"] > prev_failures:
        pool_failures_total.labels(broker=broker).inc(stats["failures"] - prev_failures)
        _last_failures[broker] = stats["failures"]