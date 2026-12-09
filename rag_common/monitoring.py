"""OpenTelemetry instrumentation shared by the API containers."""

import os
from contextlib import contextmanager
from functools import wraps
from uuid import uuid4


_tracer = None


class SafeMonitoringError:
    """Mark errors whose messages are built from controlled text, never payloads."""


def install_monitoring(app, service):
    endpoint = os.environ.get("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT")
    if not endpoint:
        return

    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.instrumentation.flask import FlaskInstrumentor
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.sdk.trace.sampling import ALWAYS_ON

    provider = TracerProvider(
        resource=Resource.create({"service.name": service}), sampler=ALWAYS_ON,
    )
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint)))
    if service == "rag-api":
        global _tracer
        _tracer = provider.get_tracer(__name__)

    def request_hook(span, environ):
        if service != "rag-api" and (attempt_id := environ.get("HTTP_X_RAG_ATTEMPT_ID")):
            span.set_attributes({
                "rag.attempt.id": attempt_id,
                "rag.attempt.perspective": "server",
                "rag.target": service,
            })

    def response_hook(span, status, headers):
        for name, value in headers:
            if name.lower() == "x-request-id":
                span.set_attribute("rag.request.id", value)

    FlaskInstrumentor.instrument_app(
        app, tracer_provider=provider, request_hook=request_hook, response_hook=response_hook,
        enable_commenter=False,
    )


def traced_step(name, summary=None):
    def decorate(function):
        @wraps(function)
        def run(*args, **kwargs):
            if _tracer is None:
                return function(*args, **kwargs)
            from opentelemetry.trace import StatusCode

            with _tracer.start_as_current_span(
                name, record_exception=False, set_status_on_exception=False,
            ) as span:
                try:
                    result = function(*args, **kwargs)
                except Exception as error:
                    description = getattr(error, "monitoring_description", None)
                    if isinstance(error, SafeMonitoringError):
                        description = str(error)
                    span.set_attributes({
                        "error.type": type(error).__name__,
                        "error.message": description or "Unexpected error in the RAG processing step.",
                    })
                    span.set_status(StatusCode.ERROR)
                    raise
                if summary:
                    span.set_attributes(summary(result))
                return result
        return run
    return decorate


@contextmanager
def outgoing_attempt(method, route, target):
    """Create a client span for targets that do not provide a server span."""
    if _tracer is None:
        yield {}, None
        return

    from opentelemetry.propagate import inject
    from opentelemetry.trace import SpanKind

    headers = {"X-RAG-Attempt-ID": uuid4().hex}
    if target != "ollama":
        inject(headers)
        yield headers, None
        return

    attributes = {
        "http.request.method": method, "url.path": route, "rag.target": target,
        "rag.attempt.id": headers["X-RAG-Attempt-ID"],
        "rag.attempt.perspective": "client",
    }
    with _tracer.start_as_current_span(
        f"{method} {route}", kind=SpanKind.CLIENT, attributes=attributes,
        record_exception=False, set_status_on_exception=False,
    ) as span:
        inject(headers)
        yield headers, span


def record_http_result(span, status):
    if span is not None:
        from opentelemetry.trace import StatusCode

        span.set_attribute("http.response.status_code", status)
        if status >= 400:
            span.set_attribute("error.message", f"Upstream returned HTTP {status}.")
            span.set_status(StatusCode.ERROR)


def record_transport_failure(span, headers, target, attempt, duration, error):
    if _tracer is None:
        return
    from opentelemetry.trace import StatusCode, get_current_span
    from time import time_ns

    error_type = type(error).__name__
    event_span = span if span is not None else get_current_span()
    attributes = {
        "rag.attempt.id": headers["X-RAG-Attempt-ID"],
        "rag.attempt.number": attempt,
        "rag.attempt.duration_ms": duration * 1000,
        "rag.target": target,
        "error.type": error_type,
        "error.message": f"{target}: {error_type}",
    }
    event_span.add_event("rag.http_attempt.failed", attributes)
    if span is not None:
        span.set_attributes(attributes)
        span.set_status(StatusCode.ERROR)
    else:
        # A target server span can finish after the caller has timed out.
        # The failure span supplies the authoritative duration for that attempt.
        ended_at = time_ns()
        failure_span = _tracer.start_span(
            "rag.http_attempt.failed",
            start_time=ended_at - round(duration * 1_000_000_000),
            attributes={**attributes, "rag.attempt.perspective": "client"},
        )
        failure_span.set_status(StatusCode.ERROR)
        failure_span.end(end_time=ended_at)
