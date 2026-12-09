"""Explicit opt-in regression against the already running monitoring pod."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
from urllib.parse import urlencode
from uuid import uuid4

import pytest
import requests
from websockets.sync.client import connect

from scripts.build_image import build_image


pytestmark = pytest.mark.podman
ROOT = Path(__file__).resolve().parents[2]


def wait_for(probe, *, timeout=40):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if result := probe():
            return result
        time.sleep(0.5)
    pytest.fail(f"Timed out waiting for {probe.__name__}")


@pytest.fixture
def grafana():
    url = os.environ.get("RAG_TEST_GRAFANA_URL", "http://127.0.0.1:3000").rstrip("/")
    user = os.environ.get("RAG_TEST_GRAFANA_USER", "admin")
    password = os.environ.get("RAG_TEST_GRAFANA_PASSWORD")
    if not password:
        pytest.fail("Set RAG_TEST_GRAFANA_PASSWORD for the existing Grafana instance.")
    session = requests.Session()
    session.auth = user, password

    try:
        response = session.get(url + "/api/dashboards/uid/rag-monitoring", timeout=10)
        if response.status_code == 401:
            pytest.fail("Grafana rejected the configured credentials (HTTP 401).")
        response.raise_for_status()
        yield url, (user, password)
    finally:
        session.close()


@pytest.fixture(scope="module")
def instrumented_api(request):
    name = "rag-monitoring-regression-" + uuid4().hex[:12]
    image = f"localhost/rag-api:{name}"
    fixture = Path(__file__).parent / "fixtures" / "monitoring_upstreams.py"
    build_image("rag-api", image)
    try:
        subprocess.run([
            "podman", "run", "-d", "--name", name, "--network", "rag-monitoring",
            "-p", "127.0.0.1::5600", "-e",
            "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=http://rag-tempo:4318/v1/traces",
            "-e", "VECTOR_API_URL=http://127.0.0.1:5500/search",
            "-e", "RAG_RETRIEVAL_TIMEOUT=0.25",
            "-e", "OLLAMA_BASE_URL=http://127.0.0.1:11434",
            image, "python", "-c", fixture.read_text(encoding="utf-8"),
        ], cwd=ROOT, check=True)
        address = subprocess.check_output(
            ["podman", "port", name, "5600/tcp"], cwd=ROOT, text=True,
        ).strip()
        url = f"http://{address}"

        def healthy():
            try:
                return requests.get(url + "/actuator/health", timeout=2).ok
            except requests.RequestException:
                return False

        wait_for(healthy)
        yield url, name
    finally:
        if not request.config.getoption("--keep-podman"):
            subprocess.run(["podman", "rm", "-f", "--ignore", name], cwd=ROOT, check=True)
            subprocess.run(["podman", "image", "rm", image], cwd=ROOT, check=True)


def attributes(span):
    return {entry["key"]: next(iter(entry["value"].values()))
            for entry in span.get("attributes", [])}


def tempo_get(path, **params):
    url = f"http://127.0.0.1:3200{path}"
    if params:
        url += "?" + urlencode(params)
    result = subprocess.check_output(
        ["podman", "exec", "rag-grafana", "wget", "-qO-", url], cwd=ROOT, timeout=15,
    )
    return json.loads(result)


def trace_spans(request_id, expected_search_spans):
    def fetch_complete_trace():
        traces = tempo_get("/api/search",
                          q=f'{{ span.rag.request.id = "{request_id}" }}').get("traces", [])
        if not traces:
            return None
        assert len(traces) == 1
        payload = tempo_get("/api/traces/" + traces[0]["traceID"])
        spans = [span for batch in payload["batches"]
                 for scope in batch["scopeSpans"] for span in scope["spans"]]
        if sum(span["name"] == "POST /search" for span in spans) == expected_search_spans:
            return spans
        return None

    return wait_for(fetch_complete_trace)


def dashboard_table(url, credentials, profile, start_ms, end_ms, expected_ids):
    browser = os.environ.get("RAG_TEST_CHROMIUM") or shutil.which("msedge")
    if not browser:
        edge = Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)"))
        browser = str(edge / "Microsoft/Edge/Application/msedge.exe")
    assert Path(browser).is_file(), "Set RAG_TEST_CHROMIUM to a Chromium browser executable."
    process = subprocess.Popen([
        browser, "--headless=new", "--disable-gpu", "--window-size=1600,1000",
        "--remote-debugging-port=0", f"--user-data-dir={profile}", url + "/login",
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        port_file = profile / "DevToolsActivePort"
        wait_for(port_file.is_file)
        port = port_file.read_text(encoding="ascii").splitlines()[0]
        pages = requests.get(f"http://127.0.0.1:{port}/json/list", timeout=5).json()
        page = next(page for page in pages if page["type"] == "page")
        with connect(page["webSocketDebuggerUrl"]) as socket:
            request_id = 0

            def cdp(method, **params):
                nonlocal request_id
                request_id += 1
                socket.send(json.dumps({"id": request_id, "method": method, "params": params}))
                while True:
                    reply = json.loads(socket.recv(timeout=20))
                    if reply.get("id") == request_id:
                        assert "error" not in reply, reply
                        return reply["result"]

            def evaluate(expression):
                reply = cdp("Runtime.evaluate", expression=expression,
                            awaitPromise=True, returnByValue=True)
                assert "exceptionDetails" not in reply, reply
                return reply["result"].get("value")

            wait_for(lambda: evaluate(f"location.origin === {json.dumps(url)}"))
            user, password = credentials
            login_body = json.dumps({"user": user, "password": password})
            expression = (
                "fetch('/login', {method:'POST', headers:{'Content-Type':'application/json'},"
                f"body:{json.dumps(login_body)}}}).then(response => response.status)"
            )
            status = evaluate(expression)
            assert status == 200, f"Grafana login failed with HTTP {status}"
            cdp("Page.navigate", url=f"{url}/d/rag-monitoring/rag-monitoring"
                                      f"?from={start_ms}&to={end_ms}&viewPanel=2")

            def read_rows():
                rows = evaluate(
                    "Array.from(document.querySelectorAll('[role=row], tr'), "
                    "row => row.innerText)"
                ) or []
                return rows if all(any(key in row for row in rows) for key in expected_ids) else None

            rows = wait_for(read_rows)
            cdp("Browser.close")
            return rows
    finally:
        if process.poll() is None:
            process.terminate()
        process.wait(timeout=10)


def ask(instrumented_api, variant):
    rag_url, name = instrumented_api
    return requests.post(
        rag_url + "/process", json={"query": "Monitoring regression", "embedding_set_id": variant},
        headers={"X-Request-ID": f"{name}-{variant}"}, timeout=15,
    )


@pytest.fixture(scope="module")
def timeout_trace(instrumented_api):
    _, name = instrumented_api
    start_ms = int(time.time()) * 1_000
    assert ask(instrumented_api, "slow").status_code == 503
    end_ms = (int(time.time()) + 1) * 1_000
    spans = trace_spans(f"{name}-slow", expected_search_spans=2)
    return start_ms, end_ms, spans


def attempt_durations(spans, span_name):
    return {attributes(span)["rag.attempt.id"]: (
        int(span["endTimeUnixNano"]) - int(span["startTimeUnixNano"])
    ) / 1_000_000 for span in spans if span["name"] == span_name}


def test_timeout_trace_correlates_caller_and_server(timeout_trace):
    _, _, spans = timeout_trace
    caller_ms = attempt_durations(spans, "rag.http_attempt.failed")
    server_ms = attempt_durations(spans, "POST /search")
    assert len(caller_ms) == 2 and caller_ms.keys() == server_ms.keys()
    assert all(250 <= caller_ms[key] < server_ms[key] for key in caller_ms)


def test_dashboard_counts_attempts_once_with_caller_duration(grafana, timeout_trace, tmp_path):
    grafana_url, credentials = grafana
    start_ms, end_ms, spans = timeout_trace
    caller_ms = attempt_durations(spans, "rag.http_attempt.failed")
    assert len(caller_ms) == 2
    embedding = next(span for span in spans if span["name"] == "POST /api/embed")
    embedding_id = attributes(embedding)["rag.attempt.id"]
    expected_ids = {*caller_ms, embedding_id}
    rows = dashboard_table(grafana_url, credentials, tmp_path / "edge",
                           start_ms, end_ms, expected_ids)
    for key in expected_ids:
        assert sum(key in row for row in rows) == 1, rows
    for key, duration in caller_ms.items():
        row = next(row for row in rows if key in row)
        assert "client" in row and "ReadTimeout" in row, row
        shown = re.search(r"([\d.,]+)\s*ms", row)
        assert shown, row
        assert float(shown[1].replace(",", ".")) == pytest.approx(duration, abs=0.01)


def test_trace_contains_only_safe_provider_error(instrumented_api):
    _, name = instrumented_api
    assert ask(instrumented_api, "bad").status_code == 502
    spans = trace_spans(f"{name}-bad", expected_search_spans=1)
    retrieval = next(span for span in spans if span["name"] == "rag.retrieval")
    assert attributes(retrieval)["error.message"] == "Retrieval returned invalid JSON."
    assert "MONITORING_TEST_PRIVATE_PROVIDER_BODY" not in json.dumps(spans)
