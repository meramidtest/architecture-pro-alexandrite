import os

import requests
from fastapi import FastAPI
from opentelemetry import trace
from opentelemetry.propagate import inject
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor


def setup_tracing() -> None:
    service_name = os.getenv("OTEL_SERVICE_NAME", "service-a")
    service_version = os.getenv("SERVICE_VERSION", "0.1.0")

    resource = Resource.create(
        {
            "service.name": service_name,
            "service.version": service_version,
        }
    )

    provider = TracerProvider(resource=resource)
    trace.set_tracer_provider(provider)

    exporter = JaegerExporter(
        collector_endpoint=os.getenv(
            "OTEL_EXPORTER_JAEGER_ENDPOINT",
            "http://simplest-collector:14268/api/traces",
        ),
    )
    provider.add_span_processor(BatchSpanProcessor(exporter))

    RequestsInstrumentor().instrument()


setup_tracing()
tracer = trace.get_tracer(__name__)

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
FastAPIInstrumentor.instrument_app(app)


@app.get("/calculate")
def calculate():
    service_b_url = os.getenv("SERVICE_B_URL", "http://service-b:8080")

    with tracer.start_as_current_span("calculate_total"):
        headers: dict[str, str] = {}
        inject(headers)
        resp = requests.get(f"{service_b_url}/orders", timeout=5, headers=headers)
        resp.raise_for_status()
        payload = resp.json()
        orders = payload.get("orders", [])
        total = sum(float(o.get("amount", 0)) for o in orders)

    return {"orders_count": len(orders), "total_amount": total}

