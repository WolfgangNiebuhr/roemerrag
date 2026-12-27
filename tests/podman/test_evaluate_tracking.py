"""Acceptance checks through the evaluation CLI and isolated tracking server."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.util import find_spec
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from threading import Thread
from uuid import uuid4

import pytest
import requests

from common import request


@pytest.fixture
def tracking():
    pytest.importorskip("mlflow")
    from mlflow import MlflowClient

    name = f"eval-tracking-{uuid4().hex[:12]}"
    image = os.environ.get("EVAL_MLFLOW_IMAGE", "ghcr.io/mlflow/mlflow:v3.19.0")

    def podman(*args):
        return subprocess.check_output(["podman", *args], text=True).strip()

    def start(port=""):
        try:
            podman(
                "run", "-d", "--name", name, "-p", f"127.0.0.1:{port}:5000",
                "-v", f"{name}:/var/lib/mlflow", image, "mlflow", "server",
                "--host", "0.0.0.0", "--port", "5000", "--workers", "1",
                "--backend-store-uri", "sqlite:////var/lib/mlflow/mlflow.db",
                "--serve-artifacts", "--artifacts-destination", "/var/lib/mlflow/artifacts",
            )
            address = podman("port", name, "5000/tcp")
            url = f"http://{address}"
            for _ in range(60):
                try:
                    if requests.get(url + "/health", timeout=2).ok:
                        return url
                except requests.RequestException:
                    pass
                time.sleep(1)
            pytest.fail(podman("logs", name))
        except subprocess.CalledProcessError:
            pytest.fail(podman("logs", name))

    def restart(port):
        podman("rm", "-f", name)
        return start(port)

    podman("volume", "create", name)
    try:
        url = start()
        yield MlflowClient(tracking_uri=url), url, restart
    finally:
        subprocess.run(["podman", "rm", "-f", name], capture_output=True)
        podman("volume", "rm", name)


@pytest.mark.podman
@pytest.mark.rag
@pytest.mark.reranker
@pytest.mark.ollama
def test_evaluate_cli_reranking_and_tracking_restart(
    vector_url, rag_url, test_id, tmp_path, tracking, e2e_ollama_url, podman_stack, monkeypatch,
):
    pytest.importorskip("deepeval")
    client, tracking_url, restart = tracking
    query = "Wer hat mit seinem Heer die Alpen überquert?"
    set_id = f"eval-{test_id}"
    vector = request(rag_url, "/evaluate/retrieve", "POST", {
        "query": query, "embedding_set_id": set_id, "include_query_vector": True,
    }, timeout=180)["vector"]

    def store(chunk_id, text, distance_scale):
        request(vector_url, "/vectors", "POST", {
            "embedding_set_id": set_id, "chunk_id": chunk_id, "chunktext": text,
            "vector": [value * distance_scale for value in vector],
        }, 201)

    store("other-1", "In Italien wurden lange Straßen gebaut.", 1)
    store("gold-1", "Hannibal überquerte damals mit seinem Heer die Alpen.", 2)
    reference = tmp_path / "references.json"
    reference.write_text(json.dumps([
        dict(kapitel="I", frage=query, antwort="Hannibal.", beleg="Hannibal überquerte … die Alpen"),
    ]), encoding="utf-8")
    info = request(rag_url, "/actuator/info")["configuredModels"]
    config = dict(name="baseline", embedding_set_id=set_id, embedding_model=info["embedding"],
                  metric="euclidean", num_results=2, top_k=1,
                  reranking=dict(enabled=False, model=info["reranker"]),
                  generation=dict(model="phi3:mini", system_prompt="Antworte kurz und nur anhand der Quelle.",
                                  user_prompt="Quelle: {context}\nFrage: {question}"))
    config_path = tmp_path / "config.json"
    env = dict(os.environ, RAG_API_BASE_URL=rag_url, VECTOR_API_BASE_URL=vector_url,
               MLFLOW_TRACKING_URI=tracking_url, PYTHONIOENCODING="utf-8")

    def cli(*args):
        proc = subprocess.run([sys.executable, "-m", "evaluate", *map(str, args)],
                              env=env, encoding="utf-8", capture_output=True, timeout=360)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        return proc.stdout.splitlines()[-1]

    def prepare(version):
        path = tmp_path / f"{version}.gold.json"
        cli("prepare-gold", "--reference", reference, "--embedding-set-id", set_id,
            "--document-version", version, "--output", path)
        return path

    def run(gold):
        config_path.write_text(json.dumps(config), encoding="utf-8")
        return cli("run", "--gold", gold, "--config", config_path, "--run-name", config["name"])

    original = prepare("v1")
    baseline = run(original)
    assert client.get_run(baseline).data.metrics["mrr"] == 0
    assert client.get_run(baseline).info.run_name == "baseline"
    config["name"] = "reranked"
    config["reranking"]["enabled"] = True
    reranked = run(original)
    result = client.get_run(reranked)
    assert result.data.metrics["mrr"] == result.data.metrics["recall_at_1"] == 1
    assert "avg_reranking_duration_seconds" in result.data.metrics

    from Ingest import pipeline

    replacement = tmp_path / "gold.txt"
    replacement.write_text("Karthago lag am Mittelmeer.", encoding="utf-8")
    import_config = tmp_path / "import.json"
    pipeline.write_json(import_config, {
        "format_version": 1, "name": "eval-reimport", "embedding_set_id": set_id,
        "chunking": {"strategy": "recursive", "parameters": {"size": 200, "overlap": 0}},
        "embedding": {"model": info["embedding"]},
    })
    monkeypatch.setenv("IMPORT_VECTOR_URL", vector_url + "/vectors")
    monkeypatch.setenv("OLLAMA_HOST_URL", e2e_ollama_url)
    assert pipeline.main(["--file", str(replacement), "--config", str(import_config),
                          "--output-dir", str(tmp_path / "reimport")]) == 0
    changed = prepare("v2")
    config.update(name="updated", top_k=2)
    updated = run(changed)
    # Stop the complete isolated RAG pod while replacing the tracking container.
    pod = f"rag-test-{podman_stack['id']}"
    subprocess.run(["podman", "pod", "stop", pod], check=True)
    try:
        assert restart(tracking_url.rsplit(":", 1)[1]) == tracking_url
        assert client.get_run(baseline).info.status == "FINISHED"
    finally:
        subprocess.run(["podman", "pod", "start", pod], check=True)
    assert client.get_run(baseline).data.metrics["mrr"] == 0
    final = client.get_run(updated)
    assert final.info.status == "FINISHED"
    assert final.data.params["gold_artifact_name"] == changed.name
    assert final.data.params["mrr_status"] == final.data.params["recall_at_2_status"] == "nicht bewertbar"
    assert "mrr" not in final.data.metrics
    assert "recall_at_1" not in final.data.metrics
    artifact = Path(client.download_artifacts(baseline, "configuration.json", str(tmp_path)))
    archived = json.loads(artifact.read_bytes())
    assert archived["config"]["name"] == "baseline"
    assert archived["effective"]["gold_artifact_name"] == original.name
    assert archived["config"]["generation"]["user_prompt"] == config["generation"]["user_prompt"]

@pytest.mark.podman
@pytest.mark.skipif(find_spec("playwright") is None, reason="requires Playwright and Edge")
def test_tracking_interruption_and_browser_compare(tracking, tmp_path, monkeypatch):
    playwright = pytest.importorskip("playwright.sync_api")
    from mlflow import MlflowClient

    from evaluate.tracking import publish

    client, url, _ = tracking
    experiment = client.create_experiment("eval-browser")
    monkeypatch.setenv("MLFLOW_SUPPRESS_PRINTING_URL_TO_STDOUT", "true")

    interrupted = {"route": None, "count": 0}

    class TrackingProxy(BaseHTTPRequestHandler):
        def forward(self):
            payload = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            if interrupted["route"] == "upload" and self.command == "PUT":
                interrupted["count"] += 1
                self.close_connection = True
                return
            response = requests.request(self.command, url + self.path, data=payload,
                                        headers={"Content-Type": self.headers.get("Content-Type", "")}, timeout=30)
            if self.path.endswith("/runs/" + str(interrupted["route"])) and self.command == "POST":
                assert response.ok
                interrupted["count"] += 1
                self.close_connection = True
                return
            self.send_response(response.status_code)
            self.send_header("Content-Type", response.headers.get("Content-Type", "application/octet-stream"))
            self.send_header("Content-Length", str(len(response.content)))
            self.end_headers()
            self.wfile.write(response.content)

        do_GET = do_POST = do_PUT = forward

        def log_message(self, *_):
            pass

    common = dict(reference_dataset_id="test-reference", embedding_set_id="test-set",
                  experiment_config_name="baseline", document_version="v1",
                  evidence_count=3, covered_evidence_count=1, retrieval_evaluable_count=1)
    first = publish(client, experiment, dict(common, top_k=5),
                    dict(mrr=0, recall_at_5=0, answer_correctness=0, no_context_count=1), {})
    monkeypatch.setenv("MLFLOW_HTTP_REQUEST_MAX_RETRIES", "0")
    with ThreadingHTTPServer(("127.0.0.1", 0), TrackingProxy) as proxy:
        worker = Thread(target=proxy.serve_forever, daemon=True)
        worker.start()
        try:
            faults = MlflowClient(tracking_uri=f"http://127.0.0.1:{proxy.server_port}")
            for failure in ("create", "upload"):
                interrupted.update(route=failure, count=0)
                before = {run.info.run_id for run in client.search_runs(experiment)}
                with pytest.raises(RuntimeError, match="evaluate_attempt_id"):
                    publish(faults, experiment, common, {"mrr": 0}, {})
                created = {run.info.run_id for run in client.search_runs(experiment)} - before
                assert len(created) == interrupted["count"] == 1
                incomplete = client.get_run(created.pop())
                assert incomplete.info.status == "RUNNING"
                matches = client.search_runs(
                    experiment, filter_string=f"tags.evaluate_attempt_id = '{incomplete.data.tags['evaluate_attempt_id']}'",
                )
                assert [run.info.run_id for run in matches] == [incomplete.info.run_id]
                if failure == "create":
                    client.delete_run(incomplete.info.run_id)

            incomplete_name = incomplete.info.run_name
            interrupted.update(route="update", count=0)
            latest = publish(faults, experiment, dict(common, top_k=10, experiment_config_name="updated",
                             document_version="v2", covered_evidence_count=0, retrieval_evaluable_count=0),
                             dict(mrr=None, recall_at_10=None, answer_correctness=0.25, no_context_count=0,
                                  additional_metric=0.75), {})
            assert interrupted["count"] == 1
            assert client.get_run(latest).info.status == "FINISHED"
        finally:
            proxy.shutdown()
            worker.join(timeout=10)
    omitted = publish(client, experiment, dict(common, top_k=15, experiment_config_name="omitted",
                                          embedding_set_id="test-set-2", covered_evidence_count=2,
                                          retrieval_evaluable_count=2),
                      dict(mrr=1, recall_at_15=1), {})
    names = {run_id: client.get_run(run_id).info.run_name for run_id in (first, latest, omitted)}
    with playwright.sync_playwright() as runtime:
        browser = runtime.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1800, "height": 1100})
        page.goto(f"{url}/#/experiments/{experiment}")
        page.get_by_text("Model training", exact=True).click()
        search = page.get_by_placeholder(re.compile("metrics.rmse"))
        search.fill("attributes.status = 'FINISHED'")
        search.press("Enter")
        page.get_by_text(incomplete_name, exact=True).wait_for(state="hidden")
        try:
            page.get_by_text(names[first], exact=True).wait_for(timeout=15000)
        except playwright.TimeoutError:
            pytest.fail(f"{page.url}\n{page.locator('body').inner_text()}")

        runs_url = page.url

        def select(run_id):
            row = page.get_by_role("row").filter(has_text=names[run_id])
            try:
                row.get_by_role("checkbox", name=re.compile("toggle row selection")).check(timeout=5000)
            except playwright.TimeoutError:
                pytest.fail(page.locator("body").inner_text())

        select(first)
        select(latest)
        page.get_by_role("button", name="Compare", exact=True).click()
        try:
            page.get_by_text("additional_metric", exact=True).first.wait_for(timeout=10000)
        except playwright.TimeoutError:
            pytest.fail(f"{page.url}\n{page.locator('body').inner_text()}")
        content = page.locator("body").inner_text()
        assert names[first] in content and names[latest] in content
        assert names[omitted] not in content
        for label in ("recall_at_5", "recall_at_10_status", "mrr_status", "nicht bewertbar",
                      "answer_correctness", "experiment_config_name", "covered_evidence_count"):
            assert label in content
        page.screenshot(path=str(tmp_path / "compare.png"), full_page=True)
        page.goto(runs_url)
        select(first)
        select(omitted)
        page.get_by_role("button", name="Compare", exact=True).click()
        for metric in ("recall_at_5", "recall_at_15"):
            page.get_by_text(metric, exact=True).first.wait_for(timeout=10000)
        browser.close()

@pytest.mark.podman
@pytest.mark.rag
@pytest.mark.ollama
def test_evaluate_real_ollama_limits(podman_stack, e2e_ollama_url, monkeypatch):
    pytest.importorskip("deepeval")
    from evaluate.judge import AnswerJudge

    # Exercise Generate in the RAG container. Change per-request limits only on
    # these test calls, leaving the Ollama service and its models untouched.
    probe = """
from unittest.mock import patch
import requests
from rag.app import app

real_post = requests.post
limits = iter(({"num_ctx": 512}, {"num_ctx": 2048, "num_predict": 1}))
outcomes = []

def limit(url, *args, **kwargs):
    payload = kwargs["json"]
    assert payload["truncate"] is payload["shift"] is False
    payload["options"] = next(limits)
    response = real_post(url, *args, **kwargs)
    outcomes.append((response.status_code, response.json().get("done_reason")))
    return response

with patch("requests.post", limit):
    for source in ("one two three four " * 4000, "The numbers are all positive integers."):
        response = app.test_client().post("/evaluate/generate", json={
            "query": "List the numbers 1 to 50, one per line.",
            "results": [{"chunk_id": "test", "chunktext": source}],
            "answer_model": "phi3:mini", "system_prompt": "Follow the instructions.",
            "user_prompt": "{context}\\n{question}",
        }, headers={"X-RAG-Evaluation-Strict-Context": "true"})
        assert response.status_code >= 400, response.get_json()
assert outcomes[0][0] >= 400 and outcomes[1] == (200, "length"), outcomes
print(outcomes)
"""
    response = subprocess.run(
        ["podman", "exec", podman_stack["rag_container"], "python", "-c", probe],
        text=True, capture_output=True, timeout=360,
    )
    assert response.returncode == 0, response.stdout + response.stderr

    actual_post = requests.post
    limits = iter(({"num_ctx": 512}, {"num_ctx": 2048, "num_predict": 1}))
    outcomes = []

    def limit(url, *args, **kwargs):
        payload = kwargs["json"]
        assert payload["truncate"] is payload["shift"] is False
        payload["options"].update(next(limits))
        response = actual_post(url, *args, **kwargs)
        outcomes.append((response.status_code, response.json().get("done_reason")))
        return response

    judge = AnswerJudge(e2e_ollama_url)
    monkeypatch.setattr("requests.post", limit)
    question = {"frage": "Who crossed the Alps?", "antwort": "Hannibal."}
    with pytest.raises(requests.HTTPError):
        judge(question, "Hannibal.", "one two three four " * 4000)
    with pytest.raises(ValueError, match="Ollama-Ausgabegrenze"):
        judge(question, "Hannibal.", "Hannibal crossed the Alps.")
    assert outcomes[0][0] >= 400
    assert outcomes[1] == (200, "length")
