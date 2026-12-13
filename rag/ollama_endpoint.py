"""Resolve Windows Ollama from a WSL container without storing a gateway IP."""

import functools
from http.client import HTTPException
import json
import os
from pathlib import Path
import socket
import urllib.request
from urllib.error import HTTPError
import time

from rag_common.monitoring import outgoing_attempt, record_http_result, record_transport_failure


DEFAULT_URL = "http://host.containers.internal:11434"


class OllamaResolutionError(RuntimeError):
    """Automatic discovery found no usable Ollama endpoint."""

    monitoring_description = "No Ollama endpoint returned a valid model list."

    def __init__(self, message, probes=()):
        super().__init__(message)
        self.probes = probes


def wsl_gateways():
    if "microsoft" not in Path("/proc/sys/kernel/osrelease").read_text().lower():
        return []
    routes = []
    for line in Path("/proc/net/route").read_text().splitlines()[1:]:
        fields = line.split()
        if len(fields) >= 8 and fields[1] == "00000000" and int(fields[3], 16) & 2:
            address = socket.inet_ntoa(int(fields[2], 16).to_bytes(4, "little"))
            routes.append((int(fields[6]), address))
    return [address for _, address in sorted(routes)]


@functools.lru_cache(maxsize=1)
def resolve_ollama_base_url():
    explicit = os.environ.get("OLLAMA_BASE_URL")
    if explicit:
        return explicit.rstrip("/")
    candidates = [DEFAULT_URL]
    try:
        candidates.extend(f"http://{address}:11434" for address in wsl_gateways())
    except (OSError, ValueError, OverflowError):
        pass
    errors = []
    # These are local connections; do not send gateway probes to an HTTP proxy.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for attempt, base_url in enumerate(dict.fromkeys(candidates), 1):
        try:
            started_at = time.perf_counter()
            with outgoing_attempt("GET", "/api/tags", "ollama") as (headers, span):
                request = urllib.request.Request(base_url + "/api/tags", headers=headers) if headers else base_url + "/api/tags"
                try:
                    with opener.open(request, timeout=3) as response:
                        if span is not None:
                            record_http_result(span, response.status)
                        payload = json.load(response)
                except HTTPError as exc:
                    record_http_result(span, exc.code)
                    raise
                except (OSError, HTTPException) as exc:
                    record_transport_failure(span, headers, "ollama", attempt,
                                             time.perf_counter() - started_at, exc)
                    raise
            if isinstance(payload, dict) and isinstance(payload.get("models"), list):
                return base_url
            cause = {"reason": "invalid_model_list"}
        except HTTPError as exc:
            cause = {"reason": "http_error", "status": exc.code}
        except (json.JSONDecodeError, UnicodeError):
            cause = {"reason": "invalid_json"}
        except (OSError, ValueError, HTTPException) as exc:
            reason = exc.reason if isinstance(exc, urllib.error.URLError) else exc
            cause = {"reason": type(reason).__name__}
            if isinstance(reason, OSError) and reason.errno is not None:
                cause["errno"] = reason.errno
        errors.append({
            "candidate": base_url, "attempt": attempt,
            "duration_ms": round((time.perf_counter() - started_at) * 1000, 3),
            **cause,
        })
    # Exceptions are not cached, so a later request retries after Ollama starts.
    raise OllamaResolutionError(
        "Ollama is unreachable. Set OLLAMA_BASE_URL explicitly if needed.", errors,
    )
