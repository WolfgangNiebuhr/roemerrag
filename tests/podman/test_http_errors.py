"""HTTP contract tests against the actual TS-03 API images."""
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.error
from urllib.parse import urlencode
import urllib.request
from uuid import uuid4

import pytest


@pytest.mark.podman
@pytest.mark.rag
@pytest.mark.reranker
def test_problem_contract_across_services(vector_url, rag_url, reranker_url):
    cases = [
        (vector_url, '/vectors', 'POST', {} ,400),
        (vector_url, '/search', 'POST', {'vector': [1]*1024, 'num_results': 'abc', 'embedding_set_id': 'test'}, 400),
        (rag_url, '/process', 'POST', {'query': 'q', 'metric': 'invalid'}, 400),
        (reranker_url, '/rerank', 'POST', 123, 400),
        (rag_url, '/process', 'GET', None, 405),
        (vector_url, '/unknown', 'GET', None, 404),
    ]
    for base, path, method, payload, expected in cases:
        request = urllib.request.Request(base + path, method=method,
            data=None if payload is None else json.dumps(payload).encode(),
            headers={'Content-Type': 'application/json', 'X-Request-ID': 'ts03-integration'})
        with pytest.raises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(request, timeout=10)
        with caught.value as response:
            body = json.load(response)
            assert response.code == body['status'] == expected
            assert response.headers.get_content_type() == 'application/problem+json'
            assert body['request_id'] == response.headers['X-Request-ID'] == 'ts03-integration'
            assert body['instance'].startswith('urn:uuid:')
            assert body['type'] == ('urn:rag:problem:invalid-request' if expected == 400 else 'about:blank')
            assert 'error' not in body
            if expected == 405:
                assert 'POST' in response.headers['Allow']


@pytest.mark.podman
@pytest.mark.rag
@pytest.mark.reranker
def test_podman_reports_healthy_api_containers(podman_stack):
    containers = (
        "rag-test-vector-" + podman_stack["id"],
        podman_stack["rag_container"],
        podman_stack["reranker_container"],
    )
    for container in containers:
        subprocess.run(["podman", "healthcheck", "run", container], check=True, timeout=15)
        state = subprocess.check_output(
            ["podman", "ps", "--filter", f"name=^{container}$", "--format", "{{.Status}}"],
            text=True, timeout=15,
        )
        assert "(healthy)" in state, f"{container}: {state}"


@pytest.mark.podman
@pytest.mark.rag
@pytest.mark.reranker
def test_every_api_endpoint_logs_request_duration(podman_stack):
    stack = podman_stack
    services = {
        "rag-api": (stack["rag_url"], stack["rag_container"], [
            ("POST", "/process"), ("POST", "/evaluate/retrieve"),
            ("POST", "/evaluate/rerank"), ("POST", "/evaluate/generate"),
        ]),
        "vector-api": (stack["vector_url"], "rag-test-vector-" + stack["id"], [
            ("GET", "/chunks"), ("GET", "/chunks/<chunk_id>"), ("DELETE", "/chunks"),
            ("POST", "/vectors"), ("POST", "/search"), ("GET", "/find"),
        ]),
        "reranker": (stack["reranker_url"], stack["reranker_container"], [("POST", "/rerank")]),
    }
    actuator = [("GET", "/actuator"), ("GET", "/actuator/health"), ("GET", "/actuator/info")]
    request_id = uuid4().hex
    start = int(time.time()) - 1
    expected_series = set()
    for service, (base, container, endpoints) in services.items():
        expected = {}
        for method, route in endpoints + actuator:
            path = route.replace("<chunk_id>", "missing-observability-chunk")
            req = urllib.request.Request(
                base + path, method=method, data=b"{}" if method == "POST" else None,
                headers={"Content-Type": "application/json", "X-Request-ID": request_id},
            )
            try:
                response = urllib.request.urlopen(req, timeout=10)
            except urllib.error.HTTPError as error:
                response = error
            with response:
                assert response.headers["X-Request-ID"] == request_id
                assert response.status in (200, 400), (service, method, route, response.status)
                expected[method, route] = response.status
            expected_series.add((service, f"{method} {route}"))

        logs = subprocess.run(["podman", "logs", container], check=True, capture_output=True,
                              text=True, timeout=15)
        entries = [json.loads(line) for output in (logs.stdout, logs.stderr) for line in output.splitlines()
                   if line.startswith("{") and request_id in line]
        access = [entry for entry in entries if entry["event"] == "http_request"]
        assert len(access) == len(expected), service
        assert {(entry["method"], entry["route"]): entry["status"] for entry in access} == expected
        assert all(entry["service"] == service and entry["request_id"] == request_id
                   and entry["duration_ms"] >= 0 for entry in access)

    if os.environ.get("RAG_TEST_MONITORING") == "1":
        assert_dashboard_request_durations(request_id, start, expected_series)


def assert_dashboard_request_durations(request_id, start, expected_series):
    dashboard = Path(__file__).resolve().parents[2] / "monitoring" / "dashboards" / "rag.json"
    panels = json.loads(dashboard.read_text(encoding="utf-8"))["panels"]
    query = next(panel for panel in panels if panel["id"] == 1)["targets"][0]["query"]
    query = query.replace("}", f' && span.rag.request.id = "{request_id}" }}', 1)
    deadline = time.monotonic() + 40
    while time.monotonic() < deadline:
        params = urlencode({"q": query, "start": start, "end": int(time.time()), "step": "1s"})
        response = subprocess.check_output(
            ["podman", "exec", "rag-grafana", "wget", "-qO-",
             f"http://127.0.0.1:3200/api/metrics/query_range?{params}"], timeout=15,
        )
        observed = set()
        for series in json.loads(response).get("series", []):
            labels = {label["key"]: label["value"].get("stringValue") for label in series["labels"]}
            if any(sample.get("value", 0) > 0 for sample in series["samples"]):
                observed.add((labels["resource.service.name"], labels["name"]))
        if observed == expected_series:
            return
        time.sleep(1)
    assert observed == expected_series
