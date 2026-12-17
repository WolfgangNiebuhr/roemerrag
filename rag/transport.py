import os
import random
import re
import time
from urllib.parse import urlsplit

import requests

from rag_common.api_logging import logger
from rag_common.monitoring import SafeMonitoringError, outgoing_attempt, record_http_result, record_transport_failure

# All adapters share bounded transport settings; generation is never retried.
CONNECT_TIMEOUT = float(os.getenv("RAG_CONNECT_TIMEOUT", "5"))
READ_TIMEOUTS = {name: float(os.getenv("RAG_" + name.upper() + "_TIMEOUT", str(default)))
                 for name, default in (("embedding", 300), ("retrieval", 60),
                                       ("reranking", 600), ("generation", 600))}


class ProviderUnavailable(RuntimeError, SafeMonitoringError):
    """A provider call could not complete successfully."""

    kind = "dependency-unavailable"


class ProviderTimeout(ProviderUnavailable):
    kind = "dependency-timeout"


class ProviderModelUnavailable(ProviderUnavailable):
    kind = "model-unavailable"


class InvalidProviderResponse(ValueError, SafeMonitoringError):
    """A provider returned data that does not meet its response contract."""


def provider_failure(response, detail, *, ollama=False, reranker=False):
    status = response.status_code
    fields = {"upstream_status": status}
    request_id = getattr(response, "headers", {}).get("X-Request-ID")
    if isinstance(request_id, str) and re.fullmatch(r"[A-Za-z0-9._-]{1,128}", request_id):
        fields["upstream_request_id"] = request_id
    try:
        body = response.json()
    except ValueError:
        body = None
    body = body if isinstance(body, dict) else {}
    problem_type = body.get("type")
    if isinstance(problem_type, str) and re.fullmatch(r"urn:rag:problem:[a-z0-9-]{1,64}|about:blank", problem_type):
        fields["upstream_problem_type"] = problem_type

    message = body.get("error")
    missing_ollama_model = (
        ollama and status == 404 and isinstance(message, str)
        and re.fullmatch(r"model .+ not found(?:, try pulling it first)?", message)
    )
    if missing_ollama_model or (reranker and status == 503 and problem_type == "urn:rag:problem:model-unavailable"):
        error = ProviderModelUnavailable(detail)
    elif reranker and status == 502:
        error = InvalidProviderResponse("Reranker rejected an invalid upstream response.")
    else:
        error = ProviderUnavailable(detail)
    error.log_fields = fields
    return error


def upstream_post(url, payload, stage, *, request_id=None):
    attempts = 1 if stage == "generation" else 2
    target = {"retrieval": "vector-api", "reranking": "reranker"}.get(stage, "ollama")
    route = urlsplit(url).path
    for attempt in range(attempts):
        started_at = time.perf_counter()
        try:
            with outgoing_attempt("POST", route, target) as (headers, span):
                if request_id:
                    headers["X-Request-ID"] = request_id
                try:
                    response = requests.post(url, json=payload,
                        timeout=(CONNECT_TIMEOUT, READ_TIMEOUTS[stage]), headers=headers)
                except (requests.Timeout, requests.ConnectionError) as exc:
                    record_transport_failure(span, headers, target, attempt + 1,
                                             time.perf_counter() - started_at, exc)
                    raise
                record_http_result(span, response.status_code)
                return response
        except (requests.Timeout, requests.ConnectionError) as exc:
            error_type = ProviderTimeout if isinstance(exc, requests.Timeout) else ProviderUnavailable
            if attempt + 1 == attempts:
                detail = " timed out." if error_type is ProviderTimeout else " is unavailable."
                error = error_type(stage + detail)
                error.log_fields = {"attempt": attempt + 1, "target": target, "error_type": type(exc).__name__}
                raise error from exc
            delay = 0.1 * (2 ** attempt) + random.uniform(0, 0.1)
            duration_ms = (time.perf_counter() - started_at) * 1000
            logger.warning(
                "upstream_retry service=rag request_id=%s stage=%s problem_type=%s "
                "attempt=%s duration_ms=%.3f",
                request_id, stage, error_type.kind, attempt + 1, duration_ms,
                extra={"api_fields": {
                    "event": "upstream_retry", "request_id": request_id, "stage": stage,
                    "problem_type": error_type.kind, "target": target,
                    "attempt": attempt + 1, "duration_ms": round(duration_ms, 3),
                    "error_type": type(exc).__name__,
                }},
            )
            time.sleep(delay)
