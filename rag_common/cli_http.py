"""HTTP transport shared by the command-line clients."""
import os

import requests

CONNECT_TIMEOUT = float(os.getenv("RAG_CONNECT_TIMEOUT", "5"))
REQUEST_TIMEOUT = float(os.getenv("RAG_CLI_TIMEOUT", "1800"))


class ApiRequestError(RuntimeError):
    def __init__(self, message, stage):
        super().__init__(message)
        self.stage = stage


def rag_api_base_url():
    return os.getenv("RAG_API_BASE_URL", "http://127.0.0.1:5600").rstrip("/")


def post_json(url, payload, operation, timeout):
    return _request_json(requests.post, url, operation, timeout, json=payload)


def get_json(url, params, operation, timeout):
    return _request_json(requests.get, url, operation, timeout, params=params)


def _request_json(request, url, operation, timeout, **kwargs):
    try:
        response = request(url, timeout=(CONNECT_TIMEOUT, timeout), **kwargs)
    except requests.Timeout as error:
        raise RuntimeError(operation + ": Zeitlimit ueberschritten.") from error
    except requests.ConnectionError as error:
        raise RuntimeError(operation + ": Dienst nicht erreichbar.") from error
    if response.status_code != 200:
        message = operation + f": HTTP {response.status_code}"
        try:
            problem = response.json()
        except ValueError:
            problem = None
        if isinstance(problem, dict):
            for key in ("title", "detail"):
                if isinstance(problem.get(key), str):
                    message += " - " + problem[key]
            # Ollama uses {"error": "..."} rather than RFC 9457.
            if not any(isinstance(problem.get(key), str) for key in ("title", "detail")):
                if isinstance(problem.get("error"), str):
                    message += " - " + problem["error"]
            for key in ("type", "request_id"):
                if isinstance(problem.get(key), str):
                    message += f" [{key}: {problem[key]}]"
        stage = problem.get("stage") if isinstance(problem, dict) else None
        raise ApiRequestError(message, stage if isinstance(stage, str) else None)
    try:
        return response.json()
    except ValueError as error:
        raise RuntimeError(operation + ": Ungueltige JSON-Antwort.") from error
