"""Shared Actuator-style health endpoints for the Flask APIs."""

import os
from concurrent.futures import ThreadPoolExecutor, wait
from threading import Lock
from time import perf_counter

from flask import abort, jsonify, request, url_for
from rag_common.api_logging import logger, request_fields

UP = "UP"
OUT_OF_SERVICE = "OUT_OF_SERVICE"
DOWN = "DOWN"
ACTUATOR_JSON = "application/vnd.spring-boot.actuator.v3+json"


def install_actuator(app, *, info, status=lambda: UP, check=None, timeout=2):
    """Register Actuator discovery, health and info on the API port."""
    build_time = os.getenv("RAG_BUILD_TIME")
    if check is not None:
        executor = ThreadPoolExecutor(max_workers=1)
        lock = Lock()
        pending = None

    def run_check(context):
        started = perf_counter()
        try:
            return UP if check() else DOWN
        except Exception as error:
            logger.warning("Health check failed", extra={"api_fields": {
                **context, "event": "health_check_failed", "stage": "health",
                "error_type": type(error).__name__,
                "duration_ms": round((perf_counter() - started) * 1000, 3),
            }})
            return DOWN

    def check_status():
        nonlocal pending
        with lock:
            if pending is None or pending.done():
                pending = executor.submit(run_check, request_fields())
            future = pending
        done, _ = wait((future,), timeout=timeout)
        return future.result() if done else DOWN

    def response_type():
        if not request.headers.get("Accept"):
            return ACTUATOR_JSON
        media_type = request.accept_mimetypes.best_match((ACTUATOR_JSON, "application/json"))
        if media_type is None:
            abort(406)
        return media_type

    def respond(payload, media_type, status_code=200):
        response = jsonify(payload)
        response.mimetype = media_type
        response.status_code = status_code
        response.vary.add("Accept")
        return response

    @app.get("/actuator")
    def actuator_links():
        media_type = response_type()
        links = {
            relation: {"href": url_for(endpoint, _external=True), "templated": False}
            for relation, endpoint in (("self", "actuator_links"), ("health", "health"), ("info", "runtime_info"))
        }
        return respond({"_links": links}, media_type)

    @app.get("/actuator/health")
    def health():
        media_type = response_type()
        current = check_status() if check is not None else status()
        return respond({"status": current}, media_type, 503 if current in (DOWN, OUT_OF_SERVICE) else 200)

    @app.get("/actuator/info")
    def runtime_info():
        media_type = response_type()
        payload = info()
        if build_time:
            payload = {**payload, "build": {"time": build_time}}
        return respond(payload, media_type)
