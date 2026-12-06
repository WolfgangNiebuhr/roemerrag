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
        events = [line for line in logs.splitlines() if f"request_id={request_id} " in line]
        assert len(events) == 2, events
        assert "upstream_retry" in events[0] and "attempt=1 " in events[0]
        assert "dependency_failure" in events[1]
        assert all("stage=retrieval problem_type=dependency-unavailable " in line for line in events)
    finally:
        subprocess.run(["podman", "start", vector_container], check=True)
