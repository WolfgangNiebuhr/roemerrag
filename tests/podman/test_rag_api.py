"""Container integration test for the RAG HTTP endpoint."""

import json
import subprocess
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from common import request


@pytest.mark.rag
@pytest.mark.podman
def test_rag_api_rejects_empty_query(rag_url):
    missing = request(rag_url, "/process", "POST", {"query": ""}, 400)
    assert missing["type"] == "urn:rag:problem:invalid-request"


@pytest.mark.rag
@pytest.mark.podman
@pytest.mark.ollama
def test_missing_ollama_answer_model_is_reported(rag_url, test_id, e2e_ollama_url):
    model = f"missing-answer-model-{test_id}"
    result = request(rag_url, "/evaluate/generate", "POST", {
        "query": "q", "results": [{"chunk_id": "c", "chunktext": "Kontext"}], "answer_model": model,
    }, expected=503)
    assert result["type"] == "urn:rag:problem:model-unavailable"
    assert result["stage"] == "generation"
    assert model not in result["detail"]


@pytest.mark.rag
@pytest.mark.podman
def test_retrieval_diagnostics_for_stored_vector(rag_url, vector_url, test_id):
    variant = "diagnostics-" + test_id
    chunk_id = f"{variant}-1"
    try:
        request(vector_url, "/vectors", "POST", {
            "chunk_id": chunk_id, "embedding_set_id": variant, "chunktext": "Kontext",
            "vector": [0., 1.] + [0.] * 1022,
        }, 201)
        result = request(rag_url, "/evaluate/retrieve", "POST", {
            "query": "q", "embedding_set_id": variant, "metric": "cosine",
            "vector": [1., 0.] + [0.] * 1022, "include_distances": True,
        })
        assert result["diagnostics"]["hits"] == [{
            "chunk_id": chunk_id, "distance": 1.0, "cosine_similarity": 0.0,
            "euclidean_distance": pytest.approx(2**0.5),
        }]
        assert result["results"] == [{
            "chunk_id": chunk_id, "embedding_set_id": variant, "chunktext": "Kontext", "distance": 1.0,
        }]
        assert "next_request" not in result
    finally:
        request(vector_url, "/chunks", "DELETE", {"document_id": variant, "embedding_set_id": variant, "from": 1})


@pytest.mark.rag
@pytest.mark.podman
def test_retrieval_retry_and_final_failure_share_request_id(podman_stack, rag_url, test_id):
    vector_container = f"rag-test-vector-{test_id}"
    request_id = f"ts36-{test_id}"
    query = Request(
        rag_url + "/evaluate/retrieve",
        data=json.dumps({"query": "q", "vector": [1.0] + [0.0] * 1023}).encode(),
        headers={"Content-Type": "application/json", "X-Request-ID": request_id},
    )

    subprocess.run(["podman", "stop", vector_container], check=True)
    try:
        with pytest.raises(HTTPError) as caught:
            urlopen(query, timeout=15)
        with caught.value as response:
            assert response.code == 503
            assert response.headers["X-Request-ID"] == request_id
            body = json.load(response)
            assert body["request_id"] == request_id
            assert body["type"] == "urn:rag:problem:dependency-unavailable"

        logs = subprocess.run(["podman", "logs", podman_stack["rag_container"]],
                              check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, encoding="utf-8").stdout
        entries = [json.loads(line) for line in logs.splitlines() if line.startswith("{") and request_id in line]
        events = [entry for entry in entries if entry["request_id"] == request_id
                  and entry["event"] != "http_request"]
        assert len(events) == 2, events
        assert events[0]["event"] == "upstream_retry" and events[0]["attempt"] == 1
        assert events[1]["event"] == "dependency_failure"
        assert all(entry["stage"] == "retrieval" and entry["problem_type"] == "dependency-unavailable"
                   for entry in events)
    finally:
        subprocess.run(["podman", "start", vector_container], check=True)
