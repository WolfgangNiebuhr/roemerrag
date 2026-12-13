"""Structured diagnostics for the Flask API processes."""

import json
import logging
import traceback
from datetime import datetime, timezone
from time import perf_counter
from uuid import uuid4

from flask import g, has_request_context


logger = logging.getLogger("rag_api")


def request_fields():
    if not has_request_context() or not hasattr(g, "request_id"):
        return {}
    return {
        "request_id": g.request_id,
        "stage": g.stage,
        "duration_ms": round((perf_counter() - g.request_started_at) * 1000, 3),
    }


class ApiLogFormatter(logging.Formatter):
    def __init__(self, service):
        super().__init__()
        self.service = service
        self.run_id = uuid4().hex

    def format(self, record):
        fields = {
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname,
            "service": self.service,
            **request_fields(),
            **getattr(record, "api_fields", {}),
        }
        fields.setdefault("event", "application_message")
        if not fields.get("request_id"):
            fields["run_id"] = self.run_id
        if record.exc_info and record.exc_info[1] is not None:
            errors = []
            seen = set()
            error = record.exc_info[1]
            while error is not None and id(error) not in seen:
                seen.add(id(error))
                errors.append({
                    "type": type(error).__name__,
                    "stack": [
                        {"file": frame.filename, "line": frame.lineno, "function": frame.name}
                        for frame in traceback.extract_tb(error.__traceback__)
                    ],
                })
                error = error.__cause__ or (None if error.__suppress_context__ else error.__context__)
            fields["exceptions"] = errors
        return json.dumps(fields, ensure_ascii=True)


def configure_api_logging(service):
    handler = logging.StreamHandler()
    handler.setFormatter(ApiLogFormatter(service))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    # The Flask response hook emits the access record without raw URLs.
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
