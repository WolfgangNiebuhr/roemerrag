import os
import random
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


class InvalidProviderResponse(ValueError, SafeMonitoringError):
    """A provider returned data that does not meet its response contract."""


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
            if attempt + 1 == attempts:
                raise ProviderUnavailable(stage + " is unavailable.") from exc
            delay = 0.1 * (2 ** attempt) + random.uniform(0, 0.1)
            duration_ms = (time.perf_counter() - started_at) * 1000
            logger.warning(
                "upstream_retry service=rag request_id=%s stage=%s problem_type=dependency-unavailable "
                "attempt=%s duration_ms=%.3f",
                request_id, stage, attempt + 1, duration_ms,
                extra={"api_fields": {
                    "event": "upstream_retry", "request_id": request_id, "stage": stage,
                    "problem_type": "dependency-unavailable", "target": target,
                    "attempt": attempt + 1, "duration_ms": round(duration_ms, 3),
                    "error_type": type(exc).__name__,
                }},
            )
            time.sleep(delay)
