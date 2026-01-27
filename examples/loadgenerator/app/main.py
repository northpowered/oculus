"""
Load Generator - Realistic microservice simulator for Oculus testing.

Generates metrics, logs, and traces to test the Oculus observability platform.
"""

import asyncio
import json
import logging
import os
import random
import time
from contextlib import asynccontextmanager
from typing import Dict, Optional

import structlog
import uvicorn
from fastapi import FastAPI, HTTPException, Response
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from prometheus_client import Counter, Gauge, Histogram, generate_latest

from workload import WorkloadGenerator

# Configuration from environment
SERVICE_NAME = os.getenv("SERVICE_NAME", "loadgenerator")
LOG_LEVEL = os.getenv("LOG_LEVEL", "info")
OTLP_ENDPOINT = os.getenv("OTLP_ENDPOINT", "localhost:4317")
WORKLOAD_ENABLED = os.getenv("WORKLOAD_ENABLED", "true").lower() == "true"
WORKLOAD_INTERVAL = int(os.getenv("WORKLOAD_INTERVAL", "5"))

# Map log level string to logging module constant
LOG_LEVEL_MAP = {
    "debug": logging.DEBUG,
    "info": logging.INFO,
    "warning": logging.WARNING,
    "error": logging.ERROR,
}

# Configure structured logging
structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(
        LOG_LEVEL_MAP.get(LOG_LEVEL.lower(), logging.INFO)
    ),
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(),
    cache_logger_on_first_use=False,
)

logger = structlog.get_logger()

# Configure OpenTelemetry
resource = Resource.create({"service.name": SERVICE_NAME})
trace.set_tracer_provider(TracerProvider(resource=resource))
tracer = trace.get_tracer(__name__)

# Configure OTLP exporter
otlp_exporter = OTLPSpanExporter(endpoint=OTLP_ENDPOINT, insecure=True)
span_processor = BatchSpanProcessor(otlp_exporter)
trace.get_tracer_provider().add_span_processor(span_processor)

# Prometheus metrics
http_requests_total = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)

http_request_duration_seconds = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
)

db_query_duration_seconds = Histogram(
    "db_query_duration_seconds",
    "Database query duration in seconds",
    ["operation"],
    buckets=[0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0],
)

active_connections = Gauge(
    "active_connections",
    "Current number of active connections",
)

business_metrics_orders_total = Counter(
    "business_metrics_orders_total",
    "Total number of orders processed",
    ["status"],
)

# Application state
app_state = {
    "users": {},
    "orders": {},
    "products": {},
    "connections": 0,
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    logger.info("starting_application", service=SERVICE_NAME)

    # Start workload generator if enabled
    if WORKLOAD_ENABLED:
        workload_gen = WorkloadGenerator(
            base_url="http://localhost:8000",
            interval=WORKLOAD_INTERVAL,
            logger=logger,
        )
        task = asyncio.create_task(workload_gen.run())
        logger.info("workload_generator_started", interval=WORKLOAD_INTERVAL)
    else:
        task = None
        logger.info("workload_generator_disabled")

    yield

    # Cleanup
    if task:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

    logger.info("shutting_down_application")


# Create FastAPI application
app = FastAPI(
    title="Load Generator",
    description="Realistic microservice simulator for observability testing",
    version="1.0.0",
    lifespan=lifespan,
)

# Instrument FastAPI with OpenTelemetry
FastAPIInstrumentor.instrument_app(app)


async def simulate_db_query(operation: str, duration: Optional[float] = None):
    """Simulate a database query with tracing."""
    with tracer.start_as_current_span(f"db.{operation}") as span:
        span.set_attribute("db.system", "postgresql")
        span.set_attribute("db.operation", operation)

        # Simulate query duration
        if duration is None:
            duration = random.uniform(0.01, 0.1)

        # Occasionally simulate slow queries
        if random.random() < 0.05:
            duration *= 10
            span.set_attribute("db.slow_query", True)

        await asyncio.sleep(duration)
        db_query_duration_seconds.labels(operation=operation).observe(duration)

        span.set_attribute("db.duration", duration)
        return duration


@app.middleware("http")
async def metrics_middleware(request, call_next):
    """Middleware to track request metrics."""
    active_connections.inc()
    app_state["connections"] += 1

    start_time = time.time()

    try:
        response = await call_next(request)
        duration = time.time() - start_time

        # Record metrics
        http_requests_total.labels(
            method=request.method,
            endpoint=request.url.path,
            status=response.status_code,
        ).inc()

        http_request_duration_seconds.labels(
            method=request.method,
            endpoint=request.url.path,
        ).observe(duration)

        # Log request
        logger.info(
            "http_request",
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            duration=duration,
            trace_id=trace.format_trace_id(
                trace.get_current_span().get_span_context().trace_id
            ),
            span_id=trace.format_span_id(
                trace.get_current_span().get_span_context().span_id
            ),
        )

        return response
    finally:
        active_connections.dec()


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy", "service": SERVICE_NAME}


@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    return Response(content=generate_latest(), media_type="text/plain")


@app.get("/api/users")
async def list_users():
    """List all users."""
    with tracer.start_as_current_span("list_users"):
        await simulate_db_query("SELECT")

        # Simulate occasional errors
        if random.random() < 0.02:
            logger.error(
                "database_error", operation="list_users", error="connection timeout"
            )
            raise HTTPException(status_code=500, detail="Database connection timeout")

        return {"users": list(app_state["users"].values())}


@app.post("/api/users")
async def create_user(user_data: Dict):
    """Create a new user."""
    with tracer.start_as_current_span("create_user") as span:
        user_id = f"user_{len(app_state['users']) + 1}"

        # Simulate validation
        await asyncio.sleep(random.uniform(0.005, 0.02))

        # Simulate DB insert
        await simulate_db_query("INSERT")

        user = {
            "id": user_id,
            "name": user_data.get("name", "Anonymous"),
            "email": user_data.get("email", f"{user_id}@example.com"),
        }
        app_state["users"][user_id] = user

        span.set_attribute("user.id", user_id)
        logger.info("user_created", user_id=user_id)

        return user


@app.get("/api/orders")
async def list_orders():
    """List all orders."""
    with tracer.start_as_current_span("list_orders"):
        await simulate_db_query("SELECT")
        return {"orders": list(app_state["orders"].values())}


@app.post("/api/orders")
async def create_order(order_data: Dict):
    """Create a new order."""
    with tracer.start_as_current_span("create_order") as span:
        order_id = f"order_{len(app_state['orders']) + 1}"

        # Simulate validation
        with tracer.start_as_current_span("validate_order"):
            await asyncio.sleep(random.uniform(0.01, 0.03))

        # Simulate inventory check
        with tracer.start_as_current_span("check_inventory"):
            await simulate_db_query("SELECT")

        # Simulate payment processing
        with tracer.start_as_current_span("process_payment") as payment_span:
            payment_duration = random.uniform(0.1, 0.5)
            await asyncio.sleep(payment_duration)

            # Occasionally simulate payment failures
            if random.random() < 0.03:
                payment_span.set_attribute("payment.status", "failed")
                logger.warning(
                    "payment_failed", order_id=order_id, reason="insufficient_funds"
                )
                business_metrics_orders_total.labels(status="failed").inc()
                raise HTTPException(status_code=402, detail="Payment failed")

            payment_span.set_attribute("payment.status", "success")

        # Create order
        await simulate_db_query("INSERT")

        order = {
            "id": order_id,
            "user_id": order_data.get("user_id"),
            "items": order_data.get("items", []),
            "total": order_data.get("total", 0.0),
            "status": "completed",
        }
        app_state["orders"][order_id] = order

        span.set_attribute("order.id", order_id)
        span.set_attribute("order.total", order["total"])

        business_metrics_orders_total.labels(status="completed").inc()
        logger.info("order_created", order_id=order_id, total=order["total"])

        return order


@app.get("/api/products")
async def list_products():
    """List all products."""
    with tracer.start_as_current_span("list_products"):
        # Simulate cache check
        with tracer.start_as_current_span("cache_check") as cache_span:
            cache_hit = random.random() < 0.7
            cache_span.set_attribute("cache.hit", cache_hit)

            if not cache_hit:
                await simulate_db_query("SELECT")
            else:
                await asyncio.sleep(0.001)

        return {
            "products": list(app_state["products"].values())
            or [
                {"id": "prod_1", "name": "Widget", "price": 9.99},
                {"id": "prod_2", "name": "Gadget", "price": 19.99},
                {"id": "prod_3", "name": "Doohickey", "price": 14.99},
            ]
        }


@app.get("/")
async def root():
    """Root endpoint with service info."""
    return {
        "service": SERVICE_NAME,
        "version": "1.0.0",
        "endpoints": [
            "/health",
            "/metrics",
            "/api/users",
            "/api/orders",
            "/api/products",
        ],
        "stats": {
            "users": len(app_state["users"]),
            "orders": len(app_state["orders"]),
            "active_connections": app_state["connections"],
        },
    }


if __name__ == "__main__":
    uvicorn.run(
        app,  # Use app object directly instead of string to avoid double import
        host="0.0.0.0",
        port=8000,
        log_config=None,  # Disable uvicorn logging to use structlog
    )
