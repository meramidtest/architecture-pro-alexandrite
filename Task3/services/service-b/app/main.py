import os

from fastapi import FastAPI
from opentelemetry import trace
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor


def setup_tracing() -> None:
    service_name = os.getenv("OTEL_SERVICE_NAME", "service-b")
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


setup_tracing()
tracer = trace.get_tracer(__name__)

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
FastAPIInstrumentor.instrument_app(app)


@app.get("/orders")
def orders():
    # Fake "orders service" payload
    with tracer.start_as_current_span("build_orders_response") as span:
        span.set_attribute("orders.source", "in-memory")
        data = [
            {"id": "o-1", "amount": 100.0},
            {"id": "o-2", "amount": 250.5},
        ]
    return {"orders": data}

