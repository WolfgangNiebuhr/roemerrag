"""Real-model ingestion, retrieval and answer generation against an isolated stack."""

import builtins
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import pytest

from common import request
from Ingest import pipeline


@pytest.mark.podman
@pytest.mark.rag
@pytest.mark.ollama
def test_process_completion_log_distinguishes_trial_variants(
    podman_stack, vector_url, rag_url, test_id, e2e_ollama_url,
):
    variant = f"trial-log-{test_id}"
    chunk_id = f"{variant}-1"
    query = "Welcher Ort ist im Test beschrieben?"
    text = "Die Quelle beschreibt Rom."
    missing_model = f"missing-trial-model-{test_id}"
    payload = {"query": query, "embedding_set_id": variant, "answer_model": "phi3:mini"}
    try:
        request(vector_url, "/vectors", "POST", {
            "embedding_set_id": variant, "chunk_id": chunk_id, "chunktext": text,
            "vector": [1.0] + [0.0] * 1023,
        }, expected=201)
        for count in (2, 3):
            result = request(rag_url, "/process", "POST", {**payload, "num_results": count}, timeout=180)
            assert result["status"] == "ok"

        failure = request(rag_url, "/process", "POST", {
            **payload, "num_results": 3, "answer_model": missing_model,
        }, expected=503, timeout=180)
        logs = subprocess.run(
            ["podman", "logs", podman_stack["rag_container"]],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
        ).stdout
        entries = [json.loads(line) for line in logs.splitlines() if line.startswith("{") and variant in line]
        completed = [entry for entry in entries if entry["event"] == "http_request"]
        assert [(entry["variant"]["num_results"], entry["outcome"]) for entry in completed] == [
            (2, "ok"), (3, "ok"), (3, "error"),
        ]
        assert completed[0]["variant"] == {
            "embedding_set_id": variant, "num_results": 2, "metric": "euclidean",
            "embedding_model": "snowflake-arctic-embed2", "top_k": 0,
            "reranker": "cross-encoder/ms-marco-MiniLM-L6-v2", "answer_model": "phi3:mini",
        }
        assert completed[-1]["variant"]["answer_model"] == missing_model
        assert completed[-1]["request_id"] == failure["request_id"]
        assert completed[-1]["stage"] == "generation"
        assert completed[-1]["problem_type"] == "model-unavailable"
        assert all(value not in logs for value in (query, text, chunk_id))
    finally:
        request(vector_url, "/chunks", "DELETE", {
            "document_id": variant, "embedding_set_id": variant, "from": 1,
        })


@pytest.mark.podman
@pytest.mark.rag
@pytest.mark.ollama
def test_cli_entry_points_against_isolated_rag(
    vector_url, rag_url, test_id, e2e_ollama_url, tmp_path,
):
    root = Path(__file__).resolve().parents[2]
    query = "Welche Stadt beherrschte das westliche Mittelmeer?"
    chunk_id = f"cli-{test_id}-1"
    chunktext = "Karthago beherrschte das westliche Mittelmeer."
    embedding_set_id = "snowflake-arctic-embed2-v2"
    request(vector_url, "/vectors", "POST", {
        "embedding_set_id": embedding_set_id,
        "chunk_id": chunk_id,
        "chunktext": chunktext,
        "vector": [1.0] + [0.0] * 1023,
    }, expected=201)
    env = {
        **os.environ,
        "RAG_API_BASE_URL": rag_url + "/",
        "RAG_API_URL": "http://127.0.0.1:1/process",
        "EMBEDDING_SET_ID": f"client-only-{test_id}",
        "PYTHONIOENCODING": "utf-8",
    }

    for script, extra in (("interact.py", ["--top_k", "0"]), ("analyze.py", [])):
        result = subprocess.run(
            [sys.executable, str(root / script), "--query", query, "--answer-model", "phi3:mini", *extra],
            cwd=tmp_path, env=env, encoding="utf-8", capture_output=True, timeout=600,
        )
        assert result.returncode == 0, f"{script}: {result.stderr}\n{result.stdout}"
        assert chunk_id in result.stdout
        if script == "interact.py":
            assert "\nAntwortgenerierung\nModell: phi3:mini\n" in result.stdout
        answer = result.stdout.partition("\nAntwort:\n")[2].casefold()
        assert any(name in answer for name in ("karthag", "carthag")), result.stdout

    exported = json.loads((tmp_path / "search_results.json").read_text(encoding="utf-8"))
    assert exported == {"query": query, "passages": [[chunk_id, chunktext]]}


@pytest.mark.podman
@pytest.mark.rag
@pytest.mark.ollama
def test_retrieve_embed_metrics_and_legacy_vector_compatibility(
    vector_url, rag_url, test_id, e2e_ollama_url,
):
    query = "Wer war Hannibal?"
    model = "snowflake-arctic-embed2"
    variant = "legacy-vector-" + test_id
    legacy_raw = request(e2e_ollama_url, "/api/embeddings", "POST", {
        "model": model, "prompt": query,
    }, timeout=120)["embedding"]
    legacy_norm = math.hypot(*legacy_raw)
    legacy = [value / legacy_norm for value in legacy_raw]
    request(vector_url, "/vectors", "POST", {
        "embedding_set_id": variant, "chunk_id": f"{variant}-1", "chunktext": query, "vector": legacy,
    }, expected=201)

    result = request(rag_url, "/evaluate/retrieve", "POST", {
        "query": query, "embedding_set_id": variant, "include_query_vector": True,
        "include_distances": True, "metric": "euclidean",
    }, timeout=120)
    assert math.dist(result["vector"], legacy) < 1e-6
    assert [hit["chunk_id"] for hit in result["results"]] == [f"{variant}-1"]
    assert result["results"][0]["distance"] < 1e-6
    metrics = result["metrics"]["embedding"]
    assert type(metrics["prompt_tokens"]) is int and metrics["prompt_tokens"] > 0
    assert "total_duration" not in metrics


@pytest.mark.podman
@pytest.mark.rag
@pytest.mark.ollama
def test_early_rome_question_end_to_end(
    vector_url, rag_url, test_id, e2e_ollama_url, tmp_path, monkeypatch,
):
    models = request(e2e_ollama_url, "/api/tags")["models"]
    assert "gemma3:4b" in {model["name"] for model in models}, "Run ollama pull gemma3:4b"
    variant = "rome-e2e-" + test_id
    corpus = Path(__file__).parent / "fixtures" / "early_rome.txt"
    monkeypatch.setenv("IMPORT_VECTOR_URL", vector_url + "/vectors")
    monkeypatch.setenv("OLLAMA_HOST_URL", e2e_ollama_url)
    config = tmp_path / "experiment.json"
    output = tmp_path / "run"
    pipeline.write_json(config, {
        "format_version": 1, "name": "early-rome-e2e", "embedding_set_id": variant,
        "chunking": {"strategy": "recursive", "parameters": {"size": 300, "overlap": 0}},
        "enrichment": {"strategy": "keywords", "parameters": {"model": "gemma3:4b"}},
        "embedding": {"model": "snowflake-arctic-embed2"},
    })

    try:
        assert pipeline.main(["--file", str(corpus), "--config", str(config),
                              "--output-dir", str(output)]) == 0
        chunks = pipeline.read_json(output / "enriched.json")["chunks"]
        chunk_ids = [f"{corpus.stem}-{index}" for index in range(1, 4)]
        assert [row["chunk_id"] for row in chunks] == chunk_ids
        assert request(vector_url, f"/chunks?embedding_set_id={variant}")["chunks"] == len(chunks)
        for row in chunks:
            assert row["enrichment"].strip()
            stored = request(vector_url, f"/chunks/{row['chunk_id']}?embedding_set_id={variant}")
            assert stored["chunktext"] == row["enrichment"] + "\n" + row["source_text"]

        result = request(rag_url, "/process", "POST", {
            "query": "Wer beherrschte in der Frühzeit Roms das westliche Mittelmeer",
            "embedding_set_id": variant,
            "metric": "euclidean",
            "num_results": 1,
            "top_k": 0,
            "answer_model": "phi3:mini",
        }, timeout=1000)

        assert result["chunks"] == [chunk_ids[0]], result
        assert result["retrieved_results"] == result["selected_results"]
        assert result["reranking"] is None
        answer = result["response"]
        assert isinstance(answer, str) and answer.strip(), result
        assert any(name in answer.casefold() for name in ("karthag", "carthag")), answer
        for key in ("embedding_duration", "retrieval_duration", "generation_duration", "pipeline_duration"):
            assert result["timings"][key] >= 0
        assert result["timings"]["pipeline_duration"] >= sum(result["timings"][key] for key in ("generation_duration", "retrieval_duration"))
        metrics = result["metrics"]
        assert result["timings"]["retrieval_duration"] >= result["timings"]["embedding_duration"]
        assert result["timings"]["reranking_duration"] is None
        for key in (
            "prompt_tokens", "answer_tokens", "answer_rate",
        ):
            value = metrics[key]
            assert isinstance(value, (builtins.int, float)) and math.isfinite(value) and value >= 0, metrics
        assert metrics["prompt_tokens"] > 0, metrics
        assert metrics["answer_tokens"] > 0, metrics
    finally:
        request(vector_url, "/chunks", "DELETE", {
            "document_id": corpus.stem, "embedding_set_id": variant, "from": 1,
        })


@pytest.mark.podman
@pytest.mark.rag
@pytest.mark.reranker
@pytest.mark.ollama
def test_rag_reranking_through_api(vector_url, rag_url, test_id, e2e_ollama_url):
    variant = "rerank-api-" + test_id
    chunk = {"chunk_id":f"{variant}-1", "embedding_set_id":variant,
             "vector":[1.0] + [0.0] * 1023,
             "chunktext":"Karthago beherrschte das westliche Mittelmeer."}
    try:
        request(vector_url, '/vectors', 'POST', chunk, 201)
        result = request(rag_url, '/process', 'POST', {'query':'Wer beherrschte das westliche Mittelmeer?',
            'embedding_set_id':variant, 'top_k':1,
            'reranker':'cross-encoder/ms-marco-MiniLM-L6-v2', 'answer_model':'phi3:mini'}, timeout=1000)
        assert result['status'] == 'ok'
        assert result['chunks'] == [chunk["chunk_id"]]
        assert result['selected_results'] == result['retrieved_results']
        assert result['reranking']['model'] == 'cross-encoder/ms-marco-MiniLM-L6-v2'
        assert result['timings']['reranking_duration'] >= 0
    finally:
        request(vector_url, '/chunks', 'DELETE', {
            'document_id': variant, 'embedding_set_id': variant, 'from': 1,
        })


@pytest.mark.podman
@pytest.mark.rag
@pytest.mark.reranker
@pytest.mark.ollama
def test_evaluation_endpoints_chain(vector_url, rag_url, test_id, e2e_ollama_url):
    variant = 'evaluation-' + test_id
    query = 'Wer beherrschte das westliche Mittelmeer?'
    chunk = {'chunk_id':f'{variant}-1', 'embedding_set_id':variant,
             'vector':[1.0]+[0.0]*1023, 'chunktext':'Karthago beherrschte das westliche Mittelmeer.'}
    try:
        request(vector_url, '/vectors', 'POST', chunk, 201)
        retrieved = request(rag_url, '/evaluate/retrieve', 'POST', {
            'query':query, 'embedding_set_id':variant,
            'include_distances':True, 'include_query_vector':True,
            'reference_text':chunk['chunktext']}, timeout=600)
        assert retrieved['results'][0]['chunk_id'] == chunk['chunk_id']
        assert len(retrieved['vector']) == 1024
        assert 'vector' not in retrieved['results'][0]
        assert {'query', 'next_request'}.isdisjoint(retrieved)
        assert 'distance' in retrieved['results'][0]
        assert retrieved['diagnostics']['hits'][0]['chunk_id'] == chunk['chunk_id']
        assert -1 <= retrieved['diagnostics']['reference']['cosine_similarity'] <= 1
        assert retrieved['diagnostics']['reference']['euclidean_distance'] >= 0
        assert retrieved['timings']['retrieval_duration'] >= 0
        ranked = request(rag_url, '/evaluate/rerank', 'POST', {
            'query': query, 'results': retrieved['results'], 'top_k': 1,
        }, timeout=600)
        assert ranked['results'][0]['chunk_id'] == chunk['chunk_id']
        assert isinstance(ranked['results'][0]['rerank_score'], (int,float))
        assert {'query', 'top_k', 'next_request'}.isdisjoint(ranked)
        generation_payload = {'query': query, 'results': ranked['results'], 'answer_model': 'phi3:mini'}
        generated = request(rag_url, '/evaluate/generate', 'POST', generation_payload, timeout=1000)
        assert generated['status'] == 'ok'
        assert generated['response'].strip()
        assert generated['chunks'] == [chunk["chunk_id"]]
        assert generated['timings']['generation_duration'] >= 0
        assert generated['answer_model'] == generation_payload['answer_model']
        assert {'query', 'results', 'request'}.isdisjoint(generated)
    finally:
        request(vector_url, '/chunks', 'DELETE', {
            'document_id': variant, 'embedding_set_id': variant, 'from': 1,
        })
