"""Integration tests for the RAG API."""

import json
from unittest.mock import Mock, patch

import numpy as np
import pytest
import requests

from rag import app as rag_app, embedding, generation, reranking, retrieval, transport
from rag_common.rag_results import InvalidResults, generation_metrics


TEST_OLLAMA_URL = "http://ollama.test:12345"


@pytest.fixture(autouse=True)
def fixed_ollama_endpoint(monkeypatch):
    monkeypatch.setattr("rag.embedding.resolve_ollama_base_url", lambda: TEST_OLLAMA_URL)
    monkeypatch.setattr("rag.generation.resolve_ollama_base_url", lambda: TEST_OLLAMA_URL)


def test_rag_api_success_with_mocked_dependencies():
    query = "Wer beherrschte das westliche Mittelmeer?"
    vector = [3.0, 4.0] + [0.0] * 1022
    retrieved = [
        {"chunktext": "Rom kontrollierte große Teile des westlichen Mittelmeers.", "chunk_id": "chunk-rome-1", "vector": [1.] + [0.] * 1023},
        {"chunktext": "Karthago war Roms bedeutender Rivale.", "chunk_id": "chunk-carthage-2"},
    ]
    ollama_embedding = Mock(status_code=200)
    ollama_embedding.json.return_value = {"embeddings": [vector]}
    for row in retrieved:
        row.update(embedding_set_id=rag_app.EMBEDDING_SET_ID, distance=0.1)
    vector_response = Mock(status_code=200)
    vector_response.json.return_value = retrieved
    ollama_answer = Mock(status_code=200)
    ollama_answer.json.return_value = {
        "model": generation.ANSWER_MODEL_NAME,
        "response": "Rom beherrschte große Teile des westlichen Mittelmeers.",
        "total_duration": 2_000_000_000,
        "load_duration": 100_000_000,
        "prompt_eval_duration": 400_000_000,
        "eval_duration": 1_000_000_000,
        "prompt_eval_count": 20,
        "eval_count": 10,
    }

    with patch("requests.post", side_effect=[ollama_embedding, vector_response, ollama_answer]) as post:
        client = rag_app.app.test_client()
        response = client.post("/process", json={"query": query, "metric": "cosine", "num_results": 2})

    assert response.status_code == 200
    body = response.get_json()
    assert body["response"] == "Rom beherrschte große Teile des westlichen Mittelmeers."
    assert body["chunks"] == ["chunk-rome-1", "chunk-carthage-2"]
    assert all("vector" not in row for row in body["retrieved_results"])
    assert "total_duration" not in body["metrics"]
    assert body["metrics"]["prompt_tokens"] == 20
    assert body["metrics"]["answer_tokens"] == 10

    assert post.call_count == 3
    embedding_call, vector_call, answer_call = post.call_args_list
    assert all(
        call.kwargs["headers"] == {"X-Request-ID": response.headers["X-Request-ID"]}
        for call in post.call_args_list
    )
    assert embedding_call.args[0] == f"{TEST_OLLAMA_URL}/api/embed"
    assert embedding_call.kwargs["json"] == {
        "model": embedding.EMBEDDING_MODEL_NAME, "input": query, "truncate": False,
    }
    assert vector_call.args[0] == retrieval.VECTOR_API_URL
    vector_payload = vector_call.kwargs["json"]
    assert vector_payload["vector"] == [0.6, 0.8] + [0.0] * 1022
    assert "include_vector" not in vector_payload
    assert vector_payload["embedding_set_id"] == rag_app.EMBEDDING_SET_ID
    assert vector_payload["metric"] == "cosine" and vector_payload["num_results"] == 2
    assert answer_call.args[0] == f"{TEST_OLLAMA_URL}/api/generate"
    assert answer_call.kwargs["timeout"] == (transport.CONNECT_TIMEOUT, transport.READ_TIMEOUTS["generation"])
    answer_payload = answer_call.kwargs["json"]
    assert answer_payload["model"] == generation.ANSWER_MODEL_NAME
    assert "Rom kontrollierte große Teile" in answer_payload["prompt"]
    assert "Karthago war Roms bedeutender Rivale." in answer_payload["prompt"]
    assert query in answer_payload["prompt"]


def test_generate_embedding_normalizes_vector(monkeypatch):
    response = Mock(status_code=200)
    response.json.return_value = {"embeddings": [[3.0, 4.0] + [0.0] * 1022]}
    post = Mock(return_value=response)
    monkeypatch.setattr("requests.post", post)

    result = embedding.generate_embedding("test query")

    assert result.tolist() == pytest.approx([0.6, 0.8] + [0.0] * 1022)
    post.assert_called_once_with(
        f"{TEST_OLLAMA_URL}/api/embed",
        json={"model": embedding.EMBEDDING_MODEL_NAME, "input": "test query", "truncate": False},
        timeout=(5, 300), headers={},
    )


@pytest.mark.parametrize("vector", [None, [], [0.0] * 1024])
def test_generate_embedding_rejects_missing_or_zero_vector(monkeypatch, vector):
    response = Mock(status_code=200)
    response.json.return_value = {"embeddings": [vector]}
    monkeypatch.setattr("requests.post", Mock(return_value=response))

    with pytest.raises(transport.InvalidProviderResponse):
        embedding.generate_embedding("test query")


@pytest.mark.parametrize("body", [{}, {"embeddings": []}, {"embeddings": [[1.0] * 1024] * 2}])
def test_generate_embedding_requires_exactly_one_embedding(monkeypatch, body):
    response = Mock(status_code=200, json=Mock(return_value=body))
    monkeypatch.setattr("requests.post", Mock(return_value=response))

    with pytest.raises(transport.InvalidProviderResponse):
        embedding.generate_embedding("test query")


@pytest.mark.parametrize("status", [400, 503])
def test_generate_embedding_rejects_http_error(monkeypatch, status):
    response = Mock(status_code=status)
    monkeypatch.setattr("requests.post", Mock(return_value=response))

    with pytest.raises(transport.ProviderUnavailable, match="Embedding is unavailable"):
        embedding.generate_embedding("test query")


def test_retrieve_hits_sends_filters_and_rejects_non_list(monkeypatch):
    response = Mock(status_code=200)
    response.json.return_value = {"results": []}
    post = Mock(return_value=response)
    monkeypatch.setattr("requests.post", post)

    with pytest.raises(InvalidResults, match="Erwartet wurde eine Liste"):
        retrieval.retrieve_hits(np.array([0.6, 0.8]), "embed-v1", "cosine", 3)

    post.assert_called_once_with(
        retrieval.VECTOR_API_URL,
        json={"vector": [0.6, 0.8], "embedding_set_id": "embed-v1", "num_results": 3, "metric": "cosine"},
        timeout=(5, 60), headers={},
    )


def test_generate_answer_converts_metrics_and_reports_http_error(monkeypatch):
    response = Mock(status_code=200)
    response.json.return_value = {
        "model": generation.ANSWER_MODEL_NAME, "response": "answer", "total_duration": 2_000_000_000,
        "load_duration": 500_000_000, "prompt_eval_duration": 250_000_000,
        "eval_duration": 1_000_000_000, "prompt_eval_count": 12, "eval_count": 8,
    }
    post = Mock(return_value=response)
    monkeypatch.setattr("requests.post", post)

    answer, metrics, _ = generation.generate_answer("context", "question")

    assert answer == "answer"
    assert metrics == {
        "total_duration": 2.0, "generation_duration": 2.0, "load_duration": 0.5,
        "prompt_eval_duration": 0.25, "eval_duration": 1.0,
        "prompt_tokens": 12, "answer_tokens": 8, "answer_rate": 8.0,
    }
    assert post.call_args.args[0] == f"{TEST_OLLAMA_URL}/api/generate"
    assert post.call_args.kwargs["json"]["prompt"] == "Kontext:\ncontext\n\nFrage: question"

    post.return_value = Mock(status_code=500, text="generation failed")
    with pytest.raises(transport.ProviderUnavailable, match="Generation is unavailable"):
        generation.generate_answer("context", "question")

@pytest.mark.parametrize("fields, expected_set", [
    ({}, rag_app.EMBEDDING_SET_ID),
    ({"embedding_set_id": "new"}, "new"),
])
def test_process_selects_embedding_set(monkeypatch, fields, expected_set):
    monkeypatch.setattr(embedding, "generate_embedding", Mock(return_value=[1]))
    search = Mock(return_value=[{"chunktext": "text", "chunk_id": "c"}])
    monkeypatch.setattr(retrieval, "retrieve_hits", search)
    monkeypatch.setattr(generation, "generate_answer", Mock(side_effect=lambda context, query, model=None, **kwargs: ("answer", {}, model or generation.ANSWER_MODEL_NAME)))
    response = rag_app.app.test_client().post("/process", json={"query": "q", **fields})
    assert response.status_code == 200
    assert search.call_args.args[1] == expected_set


def test_cli_reranking_keeps_chunktext_and_chunk_identity(monkeypatch):
    response = Mock(status_code=200)
    response.json.return_value = {"model": "model", "ranked_documents": [
        {"text": "second", "original_index": 1, "score": 0.9},
    ]}
    post = Mock(return_value=response)
    monkeypatch.setattr("requests.post", post)
    rows = [{"chunk_id": "a", "chunktext": "first"}, {"chunk_id": "b", "chunktext": "second"}]
    assert reranking.rerank_results("q", rows, "model", 1) == ([{"chunk_id": "b", "chunktext": "second"}], "model")
    assert post.call_args.kwargs["json"]["documents"] == ["first", "second"]

@pytest.mark.parametrize('results', [None, {}, [None], [{}], [{'chunk_id': 1, 'chunktext': 'text'}], [{'chunk_id': 'c', 'chunktext': None}]])
@pytest.mark.parametrize('endpoint', ['/process', '/evaluate/retrieve'])
def test_invalid_retrieval_is_502_without_generation(monkeypatch, results, endpoint):
    vector = np.array([1.0])
    embed_result = (vector, {}) if endpoint == '/evaluate/retrieve' else vector
    monkeypatch.setattr(embedding, 'generate_embedding', Mock(return_value=embed_result))
    upstream = Mock(status_code=200)
    upstream.json.return_value = results
    monkeypatch.setattr("requests.post", Mock(return_value=upstream))
    generate = Mock()
    monkeypatch.setattr(generation, 'generate_answer', generate)
    response = rag_app.app.test_client().post(endpoint, json={'query': 'q'})
    assert response.status_code == 502
    assert response.json['type'] == 'urn:rag:problem:upstream-invalid-response'
    assert response.json['stage'] == 'retrieval'
    generate.assert_not_called()


@pytest.mark.parametrize('results', [[], [{'chunk_id': 'c', 'chunktext': '  '}]])
def test_no_context_skips_generation(monkeypatch, results):
    monkeypatch.setattr(embedding, 'generate_embedding', Mock(return_value=np.array([1.0])))
    found = Mock(status_code=200)
    found.json.return_value = results
    monkeypatch.setattr(rag_app, 'upstream_post', Mock(return_value=found))
    generate = Mock()
    monkeypatch.setattr(generation, 'generate_answer', generate)
    response = rag_app.app.test_client().post('/process', json={'query': 'q'})
    assert response.status_code == 200
    assert response.json['status'] == 'no_context'
    assert response.json['chunks'] == []
    assert response.json['metrics'] is None
    generate.assert_not_called()


@pytest.mark.parametrize('value', [None, 0, -1, 'bad', True, float('nan'), float('inf')])
def test_invalid_optional_metrics_preserve_answer(monkeypatch, value):
    response = Mock(status_code=200)
    response.json.return_value = {'model': generation.ANSWER_MODEL_NAME, 'response': 'answer', 'eval_duration': value, 'eval_count': 2}
    monkeypatch.setattr("requests.post", Mock(return_value=response))
    answer, metrics, _ = generation.generate_answer('context', 'question')
    assert answer == 'answer'
    assert metrics['answer_rate'] is None
    assert metrics['total_duration'] is None

def test_invalid_retrieval_json_maps_to_problem(monkeypatch):
    response = Mock(status_code=200)
    response.json.side_effect = ValueError('private upstream body')
    monkeypatch.setattr("requests.post", Mock(return_value=response))
    monkeypatch.setattr(embedding, 'generate_embedding', Mock(return_value=np.array([1])))
    result = rag_app.app.test_client().post('/process', json={'query': 'q'})
    assert result.status_code == 502
    assert result.mimetype == 'application/problem+json'
    assert result.json['type'] == 'urn:rag:problem:upstream-invalid-response'
    assert result.json['stage'] == 'retrieval'
    assert result.json['detail'] == 'Retrieval returned invalid JSON.'


def test_unavailable_retrieval_does_not_become_no_context(monkeypatch):
    monkeypatch.setattr(embedding, 'generate_embedding', Mock(return_value=np.array([1])))
    monkeypatch.setattr("requests.post", Mock(return_value=Mock(status_code=503)))
    generate = Mock()
    monkeypatch.setattr(generation, 'generate_answer', generate)
    response = rag_app.app.test_client().post('/process', json={'query': 'q'})
    assert response.status_code == 503
    assert response.json['type'] == 'urn:rag:problem:dependency-unavailable'
    assert response.json['stage'] == 'retrieval'
    generate.assert_not_called()


@pytest.mark.parametrize("path,payload,stage", [
    ("/evaluate/retrieve", {"query": "q"}, "embedding"),
    ("/evaluate/generate", {"query": "q", "results": [{"chunk_id": "c", "chunktext": "text"}]}, "generation"),
])
def test_ollama_resolution_failure_returns_safe_problem(monkeypatch, path, payload, stage):
    error = rag_app.OllamaResolutionError("http://private-ollama.test:11434: private upstream body")
    monkeypatch.setattr("rag.embedding.resolve_ollama_base_url", Mock(side_effect=error))
    monkeypatch.setattr("rag.generation.resolve_ollama_base_url", Mock(side_effect=error))
    post = Mock()
    monkeypatch.setattr("requests.post", post)

    response = rag_app.app.test_client().post(path, json=payload)

    assert response.status_code == response.json["status"] == 503
    assert response.mimetype == "application/problem+json"
    assert response.json["type"] == "urn:rag:problem:dependency-unavailable"
    assert response.json["stage"] == stage
    assert response.json["detail"] == "Ollama ist nicht erreichbar."
    assert "private-ollama.test" not in response.text
    assert "private upstream body" not in response.text
    post.assert_not_called()


def test_metrics_zero_tokens_and_invalid_counts():
    metrics = generation_metrics({'eval_duration': 1000000000, 'eval_count': 0, 'prompt_eval_count': 1.5})
    assert metrics['answer_rate'] == 0
    assert metrics['prompt_tokens'] is None


@pytest.mark.parametrize("mapping", [[{"original_index": True, "score": 0.9}],
    [{"original_index": 2, "score": 0.9}],
    [{"original_index": 0, "score": 0.9}, {"original_index": 0, "score": 0.8}], None])
def test_reranking_rejects_invalid_mapping(monkeypatch, mapping):
    response = Mock(status_code=200)
    response.json.return_value = {"model": "m", "ranked_documents": mapping}
    monkeypatch.setattr("requests.post", Mock(return_value=response))
    with pytest.raises(transport.InvalidProviderResponse):
        reranking.rerank_results("q", [{"chunk_id":"c", "chunktext":"text"}], "m", 1)


@pytest.mark.parametrize("endpoint", ["/process", "/evaluate/rerank"])
@pytest.mark.parametrize("invalid_score", [
    {"score": float("nan")}, {"score": float("inf")}, {"score": -float("inf")},
    {"score": True}, {"score": "0.5"}, {"score": None}, {},
])
def test_rag_rejects_invalid_score_beyond_top_k(monkeypatch, endpoint, invalid_score):
    rows = [{"chunk_id": "a", "chunktext": "first"}, {"chunk_id": "b", "chunktext": "second"}]
    monkeypatch.setattr(embedding, "generate_embedding", Mock(return_value=[1]))
    monkeypatch.setattr(retrieval, "retrieve_hits", Mock(return_value=rows))
    generate = Mock()
    monkeypatch.setattr(generation, "generate_answer", generate)
    response = Mock(status_code=200)
    response.json.return_value = {"model": reranking.RERANKER_MODEL, "ranked_documents": [
        {"original_index": 0, "score": 0.9}, {"original_index": 1, **invalid_score},
    ]}
    monkeypatch.setattr("requests.post", Mock(return_value=response))
    payload = {"query": "q", "top_k": 1}
    if endpoint == "/evaluate/rerank":
        payload["results"] = rows

    result = rag_app.app.test_client().post(endpoint, json=payload)

    assert result.status_code == 502
    assert result.json["type"] == "urn:rag:problem:upstream-invalid-response"
    assert result.json["stage"] == "reranking"
    generate.assert_not_called()


def test_rag_preserves_reranker_bad_gateway_status(monkeypatch):
    monkeypatch.setattr("requests.post", Mock(return_value=Mock(status_code=502)))
    result = rag_app.app.test_client().post("/evaluate/rerank", json={
        "query": "q", "results": [{"chunk_id": "a", "chunktext": "first"}],
    })
    assert result.status_code == 502
    assert result.json["stage"] == "reranking"


@pytest.mark.parametrize("top_k", [-1, True, "1", 1.5])
def test_reranking_validation_before_embedding(monkeypatch, top_k):
    embed = Mock()
    monkeypatch.setattr(embedding, "generate_embedding", embed)
    assert rag_app.app.test_client().post('/process', json={'query':'q', 'top_k':top_k}).status_code == 400
    embed.assert_not_called()


@pytest.mark.parametrize("selected", [[], [{"chunk_id":"b", "chunktext":"second"}]])
def test_process_reranks_and_preserves_original_results(monkeypatch, selected):
    rows = [{"chunk_id":"a", "chunktext":"first"}, {"chunk_id":"b", "chunktext":"second"}]
    monkeypatch.setattr(embedding, "generate_embedding", Mock(return_value=[1]))
    monkeypatch.setattr(retrieval, "retrieve_hits", Mock(return_value=rows))
    rerank = Mock(return_value=(selected, "rerank"))
    monkeypatch.setattr(reranking, "rerank_results", rerank)
    generate = Mock(side_effect=lambda context, query, model=None, **kwargs: ("answer", {}, model or generation.ANSWER_MODEL_NAME))
    monkeypatch.setattr(generation, "generate_answer", generate)
    response = rag_app.app.test_client().post('/process', json={'query':'q', 'top_k':1,
                                            'reranker':'rerank', 'answer_model':'answer-model'})
    assert response.status_code == 200
    assert response.json['retrieved_results'] == rows
    assert response.json['selected_results'] == selected
    assert response.json['reranking']['model'] == 'rerank'
    rerank.assert_called_once_with('q', rows, 'rerank', 1, with_scores=False, post=rag_app.upstream_post)
    if selected:
        generate.assert_called_once_with('second', 'q', 'answer-model', post=rag_app.upstream_post)
    else:
        assert response.json['status'] == 'no_context'
        generate.assert_not_called()


@pytest.mark.parametrize('stage,attempts', [('embedding',2), ('generation',1)])
def test_transport_retries_are_bounded(monkeypatch, stage, attempts):
    post = Mock(side_effect=requests.Timeout())
    monkeypatch.setattr("requests.post", post)
    with pytest.raises(transport.ProviderTimeout):
        transport.upstream_post('url', {}, stage)
    assert post.call_count == attempts


def test_cli_and_http_equivalent_configuration(monkeypatch):
    import interact
    import sys
    monkeypatch.delenv("RAG_API_BASE_URL", raising=False)
    rows = [{'chunk_id':'c', 'chunktext':'text'}]
    monkeypatch.setattr(embedding, 'generate_embedding', Mock(return_value=[1]))
    monkeypatch.setattr(retrieval, 'retrieve_hits', Mock(return_value=rows))
    monkeypatch.setattr(generation, 'generate_answer', Mock(side_effect=lambda context, query, model=None, **kwargs: ('answer', {}, model or generation.ANSWER_MODEL_NAME)))
    client = rag_app.app.test_client()
    calls = []
    def request_api(url, payload, operation, timeout):
        calls.append(url)
        return client.post('/process', json=payload).json
    monkeypatch.setattr("interact.post_json", request_api)
    export = Mock()
    monkeypatch.setattr(interact, 'export_results', export)
    monkeypatch.setattr(sys, 'argv', ['interact.py', '--query','q', '--top_k','0'])
    assert interact.main() == 0
    assert calls == ["http://127.0.0.1:5600/process"]
    export.assert_called_once_with('q', rows)


@pytest.mark.parametrize("configured, explicit_options", [(False, False), (True, False), (True, True)])
def test_cli_addresses_and_rag_defaults(monkeypatch, capsys, configured, explicit_options):
    import sys
    from urllib.parse import urlsplit

    import analyze
    import interact

    monkeypatch.setenv("RAG_API_URL", "http://obsolete.example/process")
    if configured:
        base = "http://rag.example/prefix"
        prefix = "/prefix"
        monkeypatch.setenv("RAG_API_BASE_URL", base + "/")
    else:
        base = "http://127.0.0.1:5600"
        prefix = ""
        monkeypatch.delenv("RAG_API_BASE_URL", raising=False)

    monkeypatch.setattr("rag.app.EMBEDDING_SET_ID", "service-set")
    monkeypatch.setattr("rag.generation.ANSWER_MODEL_NAME", "service-answer")
    monkeypatch.setattr(reranking, "RERANKER_MODEL", "service-reranker")
    monkeypatch.setattr("interact.EMBEDDING_SET_ID", "client-set")
    monkeypatch.setattr("analyze.EMBEDDING_SET_ID", "client-set")
    rows = [{"chunk_id": "c", "chunktext": "text"}]
    retrieve = Mock(return_value=rows)
    select = Mock(return_value=(rows, None, None))
    generate = Mock(side_effect=lambda context, query, model=None, **kwargs: ("answer", {}, model or generation.ANSWER_MODEL_NAME))
    monkeypatch.setattr(embedding, "embed_query", Mock(return_value=([1], None)))
    monkeypatch.setattr(retrieval, "retrieve_hits", retrieve)
    monkeypatch.setattr(retrieval, "retrieval_distances", Mock(return_value=[]))
    monkeypatch.setattr(reranking, "select_hits", select)
    monkeypatch.setattr(generation, "generate_answer", generate)
    monkeypatch.setattr(interact, "export_results", Mock())

    client = rag_app.app.test_client()
    urls = []

    def post(url, *, json, timeout):
        urls.append(url)
        path = urlsplit(url).path.removeprefix(prefix)
        response = client.post(path, json=json)
        result = Mock(status_code=response.status_code)
        result.json.return_value = response.get_json()
        return result

    monkeypatch.setattr("requests.post", post)
    options = ["--query", "q"]
    reranker_options = []
    expected_set, expected_answer, expected_reranker = "service-set", "service-answer", "service-reranker"
    if explicit_options:
        expected_set, expected_answer, expected_reranker = "custom-set", "custom-answer", "custom-reranker"
        options.extend(["--embedding-set-id", expected_set, "--answer-model", expected_answer])
        reranker_options = ["--reranker", expected_reranker]
    monkeypatch.setattr(sys, "argv", ["interact.py", *options, *reranker_options])
    assert interact.main() == 0
    assert f"\nAntwortgenerierung\nModell: {expected_answer}\n" in capsys.readouterr().out
    assert analyze.main(options) == 0
    assert urls == [base + path for path in ("/process", "/evaluate/retrieve", "/evaluate/generate")]
    assert [call.args[1:] for call in retrieve.call_args_list] == [
        (expected_set, "cosine", 5), (expected_set, "cosine", 5),
    ]
    assert [call.args[2] for call in generate.call_args_list] == [expected_answer, expected_answer]
    assert select.call_args.args[2:] == (expected_reranker, 6)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), True, [1], "1"])
def test_embedding_invalid_provider_vectors(monkeypatch, value):
    response = Mock(status_code=200)
    response.json.return_value = {"embeddings": [[value] + [0.0] * 1023]}
    monkeypatch.setattr("requests.post", Mock(return_value=response))
    with pytest.raises(transport.InvalidProviderResponse, match='Embedding returned an invalid vector'):
        embedding.generate_embedding('q')


@pytest.mark.parametrize("path", ["/process", "/evaluate/retrieve"])
def test_wrong_provider_dimension_fails_before_retrieval(monkeypatch, path):
    provider = Mock(status_code=200, json=lambda: {"embeddings": [[1.0] * 1023]})
    post = Mock(return_value=provider)
    monkeypatch.setattr("requests.post", post)
    response = rag_app.app.test_client().post(path, json={"query": "q"})
    assert response.status_code == 502
    assert response.json["type"] == "urn:rag:problem:upstream-invalid-response"
    assert response.json["stage"] == "embedding"
    post.assert_called_once()


@pytest.mark.parametrize('body', [{}, {'response':None}, {'response':3}, []])
def test_generation_rejects_invalid_provider_answer(monkeypatch, body):
    response = Mock(status_code=200)
    response.json.return_value = body
    monkeypatch.setattr("requests.post", Mock(return_value=response))
    with pytest.raises(transport.InvalidProviderResponse, match='Generation returned an invalid answer'):
        generation.generate_answer('text', 'q')


@pytest.mark.parametrize('endpoint', ['rerank', 'generate'])
def test_invalid_client_results_remain_a_validation_problem(monkeypatch, endpoint):
    post = Mock()
    monkeypatch.setattr("requests.post", post)
    response = rag_app.app.test_client().post('/evaluate/' + endpoint, json={
        'query': 'q', 'results': [{'chunk_id': 'c', 'chunktext': None}],
    })
    assert response.status_code == 400
    assert response.json['type'] == 'urn:rag:problem:invalid-request'
    assert response.json['stage'] == 'validation'
    assert response.json['errors'][0]['pointer'] == '/results'
    post.assert_not_called()


@pytest.mark.parametrize('value', [None, '', ' ', 42])
def test_invalid_answer_model_rejected_before_embedding(monkeypatch, value):
    embed = Mock()
    monkeypatch.setattr(embedding, 'generate_embedding', embed)
    assert rag_app.app.test_client().post('/process', json={'query':'q','answer_model':value}).status_code == 400
    embed.assert_not_called()


def test_answer_model_configuration_defaults_and_override():
    import os
    import subprocess
    import sys
    environment = dict(os.environ)
    environment.pop('ANSWER_MODEL', None)
    code = 'from rag.embedding_config import ANSWER_MODEL; print(ANSWER_MODEL)'
    result = subprocess.check_output([sys.executable, '-c', code], env=environment, text=True)
    assert result.strip() == 'gemma4:e4b'
    environment['ANSWER_MODEL'] = 'custom-model'
    assert subprocess.check_output([sys.executable, '-c', code], env=environment, text=True).strip() == 'custom-model'


@pytest.mark.parametrize('mode', ['plain', 'rerank', 'empty', 'empty_rerank'])
def test_pipeline_timings_include_all_steps_and_no_context(monkeypatch, mode):
    from types import SimpleNamespace
    clock = iter(range(20))
    fake_time = SimpleNamespace(monotonic=lambda: next(clock))
    monkeypatch.setattr("rag.app.time", fake_time)
    monkeypatch.setattr("rag.reranking.time", fake_time)
    rows = [{'chunk_id':'c', 'chunktext':'text'}]
    monkeypatch.setattr(embedding, 'generate_embedding', Mock(return_value=[1]))
    monkeypatch.setattr(retrieval, 'retrieve_hits', Mock(return_value=[] if mode == 'empty' else rows))
    monkeypatch.setattr(reranking, 'rerank_results', Mock(return_value=([] if mode == 'empty_rerank' else rows, reranking.RERANKER_MODEL)))
    generate = Mock(side_effect=lambda context, query, model=None, **kwargs: ('answer', {}, model or generation.ANSWER_MODEL_NAME))
    monkeypatch.setattr(generation, 'generate_answer', generate)
    enabled = mode in ('rerank', 'empty_rerank')
    body = rag_app.app.test_client().post('/process', json={'query':'q', 'top_k':1 if enabled else 0}).json
    assert body['timings'] == {'embedding_duration':1, 'retrieval_duration':2,
                               'generation_duration':1, 'reranking_duration':1 if enabled else None,
                               'pipeline_duration':8 if enabled else 6}
    if mode in ('empty', 'empty_rerank'):
        assert body['metrics'] is None
        generate.assert_not_called()
    else:
        generate.assert_called_once()


def test_generation_duration_has_compatible_alias():
    metrics = generation_metrics({'total_duration':1500000000})
    assert metrics['generation_duration'] == metrics['total_duration'] == 1.5


@pytest.mark.parametrize('payload', [{}, {'query':'q'}, {'query':'q','results':[{}]},
    {'query':'q','results':'bad'}, {'query':'q','results':[{'chunk_id':'c','chunktext':None}]}])
@pytest.mark.parametrize('endpoint', ['rerank','generate'])
def test_evaluation_validates_before_dependencies(monkeypatch, payload, endpoint):
    post = Mock()
    monkeypatch.setattr("requests.post", post)
    response = rag_app.app.test_client().post('/evaluate/' + endpoint, json=payload)
    assert response.status_code == 400
    post.assert_not_called()


def test_evaluation_chain_is_reusable_and_isolated(monkeypatch):
    rows = [{'chunk_id':'a','chunktext':'first','distance':0.1},
            {'chunk_id':'b','chunktext':'second','distance':0.2}]
    embed = Mock(return_value=(np.array([1.0]), {'prompt_tokens':3}))
    search = Mock(return_value=rows)
    monkeypatch.setattr(embedding, 'generate_embedding', embed)
    monkeypatch.setattr(retrieval, 'retrieve_hits', search)
    response = Mock(status_code=200)
    response.json.return_value = {'model': reranking.RERANKER_MODEL, 'ranked_documents':[{'original_index':1,'score':0.9}]}
    post = Mock(return_value=response)
    monkeypatch.setattr("requests.post", post)
    generate = Mock(side_effect=lambda context, query, model=None, **kwargs: ('answer', {'generation_duration':1}, model or generation.ANSWER_MODEL_NAME))
    monkeypatch.setattr(generation, 'generate_answer', generate)
    client = rag_app.app.test_client()
    retrieved = client.post('/evaluate/retrieve', json={'query':'q'}).json
    assert retrieved['results'] == rows
    assert 'diagnostics' not in retrieved
    assert 'vector' not in retrieved
    assert retrieved['metrics']['embedding']['prompt_tokens'] == 3
    post.assert_not_called()
    generate.assert_not_called()
    embed.reset_mock()
    search.reset_mock()
    ranked_response = client.post('/evaluate/rerank', json={'query':'q', 'results':retrieved['results'], 'top_k':1})
    assert ranked_response.status_code == 200
    ranked = ranked_response.json
    assert ranked['results'][0]['chunk_id'] == 'b'
    assert ranked['results'][0]['distance'] == 0.2
    assert ranked['results'][0]['rerank_score'] == 0.9
    assert ranked['results'][0]['original_index'] == 1
    embed.assert_not_called()
    search.assert_not_called()
    post.reset_mock()
    result = client.post('/evaluate/generate', json={
        'query':'q', 'results':ranked['results'], 'answer_model':'model',
        'system_prompt':'system', 'user_prompt':'{question}: {context}',
    })
    assert result.status_code == 200
    assert result.json['context'] == 'second'
    assert 'generation_duration' not in result.json['metrics']
    generate.assert_called_once_with('second','q','model', system_prompt='system', user_prompt='{question}: {context}',
                                     post=rag_app.upstream_post)
    post.assert_not_called()
    embed.assert_not_called()
    search.assert_not_called()


@pytest.mark.parametrize('endpoint', ['rerank','generate'])
def test_empty_evaluation_does_not_call_provider(monkeypatch, endpoint):
    post = Mock()
    monkeypatch.setattr("requests.post", post)
    response = rag_app.app.test_client().post('/evaluate/' + endpoint, json={'query':'q','results':[]})
    assert response.status_code == 200
    assert response.json['status'] == 'no_context'
    post.assert_not_called()


@pytest.mark.parametrize("top_k, only_blank, expected_chunks, expected_context", [
    (1, False, ["b"], "second"),
    (0, False, ["a", "b"], "first\nsecond"),
    (1, True, [], ""),
])
def test_process_and_evaluation_share_business_steps(
    monkeypatch, top_k, only_blank, expected_chunks, expected_context,
):
    rows = [{"chunk_id": "blank", "chunktext": " \t", "distance": 0.1}]
    if not only_blank:
        rows.extend([
            {"chunk_id": "a", "chunktext": "first", "distance": 0.2},
            {"chunk_id": "b", "chunktext": "second", "distance": 0.3},
        ])
    for row in rows:
        row["embedding_set_id"] = rag_app.EMBEDDING_SET_ID

    def embed(query, with_metrics=False, *, post):
        vector = np.array([1.0])
        return (vector, {}) if with_metrics else vector

    monkeypatch.setattr(embedding, "generate_embedding", embed)
    found = Mock(status_code=200)
    found.json.return_value = rows
    ranked = Mock(status_code=200)
    ranked.json.return_value = {"model": "rerank", "ranked_documents": [{"original_index": 1, "score": 0.9}]}
    reranker = Mock(return_value=ranked)

    def post(url, payload, stage):
        if stage == "retrieval":
            return found
        assert stage == "reranking"
        return reranker(url, payload, stage)

    monkeypatch.setattr(rag_app, "upstream_post", post)
    generator = Mock(side_effect=lambda context, query, model=None, **kwargs: ("answer", {"answer_tokens": 1}, model or generation.ANSWER_MODEL_NAME))
    monkeypatch.setattr(generation, "generate_answer", generator)

    steps = Mock()
    business_steps = [
        (embedding, "embed_query"), (retrieval, "retrieve_hits"),
        (reranking, "select_hits"), (generation, "generate_from_hits"),
    ]
    expected_steps = [name for _, name in business_steps]
    for module, name in business_steps:
        spy = Mock(wraps=getattr(module, name))
        steps.attach_mock(spy, name)
        monkeypatch.setattr(module, name, spy)

    client = rag_app.app.test_client()
    payload = {"query": "q", "top_k": top_k, "answer_model": "answer-model", "reranker": "rerank"}
    process = client.post("/process", json=payload)
    assert process.status_code == 200
    assert [call[0] for call in steps.mock_calls] == expected_steps
    steps.reset_mock()

    retrieved = client.post("/evaluate/retrieve", json=payload)
    assert retrieved.status_code == 200
    assert retrieved.json["results"] == rows[1:]
    selected = client.post("/evaluate/rerank", json={
        "query": "q", "results": retrieved.json["results"], "top_k": top_k, "reranker": "rerank",
    })
    assert selected.status_code == 200
    generated = client.post("/evaluate/generate", json={
        "query": "q", "results": selected.json["results"], "answer_model": "answer-model",
    })
    assert generated.status_code == 200
    assert [call[0] for call in steps.mock_calls] == expected_steps

    for field in ("status", "response", "metrics", "chunks"):
        assert process.json[field] == generated.json[field]
    assert process.json["chunks"] == expected_chunks
    assert generated.json["context"] == expected_context
    assert set(process.json) == {
        "retrieved_results", "selected_results", "reranking", "timings", "chunks", "status", "response", "metrics",
        "answer_model",
    }
    assert process.json["answer_model"] == ("answer-model" if expected_chunks else None)
    assert process.json["retrieved_results"] == [
        {"chunk_id": row["chunk_id"], "chunktext": row["chunktext"]}
        for row in rows[1:]
    ]
    assert process.json["selected_results"] == [
        {"chunk_id": row["chunk_id"], "chunktext": row["chunktext"]}
        for row in rows[1:] if row["chunk_id"] in expected_chunks
    ]
    if top_k and not only_blank:
        assert [call.args[1]["documents"] for call in reranker.call_args_list] == [
            ["first", "second"], ["first", "second"],
        ]
        assert selected.json["results"][0]["original_index"] == 1
        assert selected.json["results"][0]["rerank_score"] == 0.9
    else:
        reranker.assert_not_called()
    if expected_chunks:
        assert [call.args for call in generator.call_args_list] == [
            (expected_context, "q", "answer-model"), (expected_context, "q", "answer-model"),
        ]
    else:
        assert process.json["status"] == "no_context"
        generator.assert_not_called()


@pytest.mark.parametrize("endpoint", ["/process", "/evaluate/retrieve"])
@pytest.mark.parametrize("only_blank", [False, True])
def test_retrieval_timing_includes_text_filter(monkeypatch, endpoint, only_blank):
    from types import SimpleNamespace

    elapsed = 0
    monkeypatch.setattr("rag.app.time", SimpleNamespace(monotonic=lambda: elapsed))
    monkeypatch.setattr(embedding, "embed_query", Mock(return_value=(np.array([1.0]), {})))
    monkeypatch.setattr(generation, "generate_answer", Mock(side_effect=lambda context, query, model=None, **kwargs: ("answer", {}, model or generation.ANSWER_MODEL_NAME)))
    usable = {"chunk_id": "text", "chunktext": " Text ", "distance": 0.2,
              "embedding_set_id": rag_app.EMBEDDING_SET_ID}
    rows = [{"chunk_id": "blank", "chunktext": "\t\u2003"}]
    if not only_blank:
        rows.append({**usable, "vector": [1]})
    original_filter = retrieval.usable_hits

    def filter_hits(results):
        nonlocal elapsed
        elapsed += 3
        return original_filter(results)

    def post(url, payload, stage):
        nonlocal elapsed
        if stage == "retrieval":
            elapsed += 2
            return Mock(status_code=200, json=Mock(return_value=rows))
        assert stage == "reranking"
        assert not only_blank
        assert payload["documents"] == [" Text "]
        elapsed += 7
        return Mock(status_code=200, json=Mock(return_value={
            "model": payload["model"],
            "ranked_documents": [{"original_index": 0, "score": 0.9}],
        }))

    monkeypatch.setattr("rag.retrieval.usable_hits", filter_hits)
    monkeypatch.setattr(rag_app, "upstream_post", post)
    payload = {"query": "q", "top_k": 1}
    if endpoint == "/evaluate/retrieve":
        payload["include_distances"] = True
    response = rag_app.app.test_client().post(endpoint, json=payload)

    assert response.status_code == 200
    body = response.json
    assert body["timings"]["retrieval_duration"] == 5
    if endpoint == "/process":
        assert body["status"] == ("no_context" if only_blank else "ok")
        assert body["retrieved_results"] == ([] if only_blank else [{"chunk_id": "text", "chunktext": " Text "}])
        assert body["timings"]["pipeline_duration"] == (5 if only_blank else 12)
    else:
        assert [row["chunk_id"] for row in body["diagnostics"]["hits"]] == ([] if only_blank else ["text"])
        assert body["results"] == ([] if only_blank else [usable])
        assert "next_request" not in body


@pytest.mark.parametrize("reported_tokens", [0, 12, None])
def test_evaluate_chain_preserves_hit_contract_and_metrics(monkeypatch, reported_tokens):
    from types import SimpleNamespace

    elapsed = 0
    clock = SimpleNamespace(monotonic=lambda: elapsed)
    monkeypatch.setattr("rag.app.time", clock)
    monkeypatch.setattr("rag.reranking.time", clock)
    vector = [1.0] + [0.0] * 1023
    hit = {"embedding_set_id": "set", "chunk_id": "c", "chunktext": "Text", "distance": 0.0}
    token_counts = {} if reported_tokens is None else {"prompt_eval_count": reported_tokens}
    responses = {
        "embedding": (2, {"embeddings": [vector], "total_duration": 1_000_000_000, **token_counts}),
        "retrieval": (3, [{**hit, "id": 42, "internal": "private", "vector": vector}]),
        "reranking": (5, {"model": reranking.RERANKER_MODEL, "ranked_documents": [{"original_index": 0, "score": 0.9}]}),
        "generation": (7, {"model": generation.ANSWER_MODEL_NAME, "response": "Answer", "eval_duration": 2_000_000_000,
                            "eval_count": 8, **token_counts}),
    }

    def post(url, payload, stage):
        nonlocal elapsed
        duration, body = responses[stage]
        elapsed += duration
        return Mock(status_code=200, json=Mock(return_value=body))

    monkeypatch.setattr(rag_app, "upstream_post", post)
    client = rag_app.app.test_client()
    retrieved = client.post("/evaluate/retrieve", json={
        "query": "q", "embedding_set_id": "set", "include_distances": True, "top_k": 1,
    })
    assert retrieved.status_code == 200
    body = retrieved.json
    assert body["results"] == [hit]
    assert "query" not in body
    assert body["diagnostics"]["hits"][0]["distance"] == 0.0
    assert body["timings"] == {"embedding_duration": 2, "retrieval_duration": 5}
    assert body["metrics"]["embedding"]["prompt_tokens"] == reported_tokens
    assert "total_duration" not in body["metrics"]["embedding"]

    ranked = client.post("/evaluate/rerank", json={"query": "q", "results": body["results"], "top_k": 1})
    assert ranked.status_code == 200
    selected = {**hit, "original_index": 0, "rerank_score": 0.9}
    assert ranked.json["results"] == [selected]
    assert {"query", "top_k"}.isdisjoint(ranked.json)
    assert ranked.json["timings"] == {"reranking_duration": 5}
    assert ranked.json["metrics"] == {"input_count": 1, "selected_count": 1}

    for results, expected in [(body["results"], hit), (ranked.json["results"], selected)]:
        generated = client.post("/evaluate/generate", json={"query": "q", "results": results})
        assert generated.status_code == 200
        assert generated.json["chunks"] == [expected["chunk_id"]]
        assert generated.json["context"] == expected["chunktext"]
        assert {"query", "results"}.isdisjoint(generated.json)
        assert generated.json["answer_model"] == generation.ANSWER_MODEL_NAME
        assert "request" not in generated.json
        assert generated.json["timings"] == {"generation_duration": 7}
        assert generated.json["metrics"]["prompt_tokens"] == reported_tokens
        assert generated.json["metrics"]["answer_tokens"] == 8
        assert "eval_duration" not in generated.json["metrics"]
        assert generated.json["metrics"]["answer_rate"] == 4

    pipeline = client.post("/process", json={"query": "q", "embedding_set_id": "set", "top_k": 1})
    assert pipeline.status_code == 200
    assert pipeline.json["timings"] == {
        **body["timings"], **ranked.json["timings"], **generated.json["timings"],
        "pipeline_duration": 17,
    }


@pytest.mark.parametrize("invalid_fields", [
    {}, {"distance": "0"}, {"distance": True}, {"distance": float("inf")},
    {"distance": float("nan")}, {"distance": 0, "embedding_set_id": "other"},
])
def test_evaluate_retrieve_rejects_invalid_vector_hit(monkeypatch, invalid_fields):
    hit = {"chunk_id": "c", "chunktext": "Text", "embedding_set_id": "set", **invalid_fields}
    monkeypatch.setattr(rag_app, "upstream_post", Mock(return_value=Mock(
        status_code=200, json=Mock(return_value=[hit]),
    )))
    response = rag_app.app.test_client().post("/evaluate/retrieve", json={
        "query": "q", "embedding_set_id": "set", "vector": [1.0] + [0.0] * 1023,
    })
    assert response.status_code == 502


def test_evaluate_validates_only_its_own_options(monkeypatch):
    hit = {"chunk_id": "c", "chunktext": "Text", "embedding_set_id": "set", "distance": 0}
    post = Mock(side_effect=[
        Mock(status_code=200, json=Mock(return_value=[hit])),
        *[Mock(status_code=200, json=Mock(return_value={"model": "answer", "response": "Answer"})) for _ in range(3)],
    ])
    monkeypatch.setattr(rag_app, "upstream_post", post)
    client = rag_app.app.test_client()
    unrelated_generation = {"answer_model": False, "system_prompt": False, "user_prompt": "{unknown}"}
    retrieve_request = {
        "query": "q", "embedding_set_id": "set", "vector": [1.0] + [0.0] * 1023,
        "top_k": -1, "reranker": False, **unrelated_generation,
    }
    retrieved = client.post("/evaluate/retrieve", json=retrieve_request)
    assert retrieved.status_code == 200
    assert "next_request" not in retrieved.json

    unrelated_search = {"metric": "invalid", "num_results": -1, "embedding_set_id": False}
    ranked = client.post("/evaluate/rerank", json={
        "query": "q", "results": retrieved.json["results"], "top_k": 0, **unrelated_search, **unrelated_generation,
    })
    assert ranked.status_code == 200
    assert "next_request" not in ranked.json

    generation_request = {
        "query": "q", "results": retrieved.json["results"], "answer_model": "answer",
        "system_prompt": "System", "user_prompt": "{question}: {context}",
    }
    direct = client.post("/evaluate/generate", json=generation_request)
    assert direct.status_code == 200
    assert direct.json["answer_model"] == "answer"
    assert "request" not in direct.json
    generated = client.post("/evaluate/generate", json={
        **generation_request, "results": ranked.json["results"], **unrelated_search, "top_k": -1, "reranker": False,
    })
    assert generated.status_code == 200
    assert generated.json["answer_model"] == "answer"
    assert "request" not in generated.json
    repeated = client.post("/evaluate/generate", json=generation_request)
    assert repeated.status_code == 200
    assert repeated.json["response"] == generated.json["response"]
    assert [call.args[2] for call in post.call_args_list] == ["retrieval", "generation", "generation", "generation"]
    for call in post.call_args_list[1:]:
        assert call.args[1] == {"model": "answer", "stream": False, "system": "System", "prompt": "q: Text"}


@pytest.mark.parametrize(("path", "field", "value"), [
    ("/evaluate/retrieve", "metric", "invalid"),
    ("/evaluate/rerank", "top_k", -1),
    ("/evaluate/rerank", "reranker", False),
    ("/evaluate/generate", "answer_model", False),
    ("/evaluate/generate", "system_prompt", False),
])
def test_evaluate_rejects_invalid_own_options_before_provider_access(monkeypatch, path, field, value):
    post = Mock()
    monkeypatch.setattr(rag_app, "upstream_post", post)
    response = rag_app.app.test_client().post(path, json={
        "query": "q", "results": [{"chunk_id": "c", "chunktext": "Text"}], field: value,
    })
    assert response.status_code == 400
    assert response.json["stage"] == "validation"
    assert response.json["errors"][0]["pointer"] == f"/{field}"
    post.assert_not_called()


def test_evaluate_reports_timings_when_model_calls_are_skipped(monkeypatch):
    post = Mock(return_value=Mock(status_code=200, json=Mock(return_value=[])))
    monkeypatch.setattr(rag_app, "upstream_post", post)
    client = rag_app.app.test_client()
    retrieved = client.post("/evaluate/retrieve", json={
        "query": "q", "vector": [1.0] + [0.0] * 1023,
    })
    assert retrieved.status_code == 200
    assert retrieved.json["timings"]["embedding_duration"] is None
    assert retrieved.json["metrics"]["embedding"] is None
    ranked = client.post("/evaluate/rerank", json={"query": "q", "results": retrieved.json["results"], "top_k": 0})
    assert ranked.status_code == 200
    assert ranked.json["timings"]["reranking_duration"] is None
    generated = client.post("/evaluate/generate", json={"query": "q", "results": ranked.json["results"]})
    assert generated.status_code == 200
    assert generated.json["timings"]["generation_duration"] >= 0
    assert generated.json["metrics"] is None
    post.assert_called_once()
    assert post.call_args.args[2] == "retrieval"


@pytest.mark.parametrize("top_k", [0, 1])
def test_evaluate_rerank_preserves_caller_supplied_texts(monkeypatch, top_k):
    rows = [{"chunk_id": "blank", "chunktext": "\t\u2003"}, {"chunk_id": "text", "chunktext": " Text "}]
    ranked = Mock(status_code=200, json=Mock(return_value={
        "model": reranking.RERANKER_MODEL,
        "ranked_documents": [{"original_index": 1, "score": 0.9}],
    }))
    post = Mock(return_value=ranked)
    monkeypatch.setattr(rag_app, "upstream_post", post)
    response = rag_app.app.test_client().post("/evaluate/rerank", json={"query": "q", "results": rows, "top_k": top_k})

    assert response.status_code == 200
    assert response.json["metrics"]["input_count"] == 2
    if top_k:
        assert post.call_args.args[1]["documents"] == ["\t\u2003", " Text "]
        assert response.json["results"] == [{**rows[1], "original_index": 1, "rerank_score": 0.9}]
    else:
        post.assert_not_called()
        assert response.json["results"] == rows


def test_retrieve_accepts_cached_vector(monkeypatch):
    embed = Mock()
    search = Mock(return_value=[])
    monkeypatch.setattr(embedding, 'generate_embedding', embed)
    monkeypatch.setattr(retrieval, 'retrieve_hits', search)
    vector = [1.0] + [0.0] * 1023
    response = rag_app.app.test_client().post('/evaluate/retrieve', json={
        'query': 'q', 'vector': vector,
        'include_query_vector': True,
    })
    assert response.status_code == 200
    assert response.json['vector'] == vector
    assert 'next_request' not in response.json
    assert not search.call_args.kwargs['include_vector']
    assert response.json['embedding_model'] is None
    assert response.json['timings']['embedding_duration'] is None
    embed.assert_not_called()


def test_retrieval_diagnostics_preserve_hits_and_compare_reference(monkeypatch):
    embed = Mock(side_effect=[
        (np.array([1.] + [0.] * 1023), {}),
        np.array([-1.] + [0.] * 1023),
    ])
    rows = [
        {'chunk_id': 'a', 'chunktext': 'first', 'vector': [0.6, 0.8] + [0.] * 1022, 'distance': 0.4},
        {'chunk_id': 'b', 'chunktext': 'second', 'vector': [0.] * 1024, 'distance': 1.0},
    ]
    monkeypatch.setattr(embedding, 'generate_embedding', embed)
    search = Mock(return_value=rows)
    monkeypatch.setattr(retrieval, 'retrieve_hits', search)
    response = rag_app.app.test_client().post('/evaluate/retrieve', json={
        'query': 'question', 'metric': 'cosine', 'include_distances': True, 'reference_text': 'gold',
    })
    assert response.status_code == 200
    body = response.json
    assert search.call_args.kwargs['include_vector'] is True
    assert 'vector' not in body
    assert body['results'] == [
        {'chunk_id': 'a', 'chunktext': 'first', 'distance': 0.4},
        {'chunk_id': 'b', 'chunktext': 'second', 'distance': 1.0},
    ]
    assert 'reference_text' not in body
    assert body['diagnostics']['hits'][0] == {
        'chunk_id': 'a', 'distance': 0.4, 'cosine_similarity': pytest.approx(0.6),
        'euclidean_distance': pytest.approx((0.4**2 + 0.8**2)**0.5),
    }
    assert body['diagnostics']['hits'][1] == {
        'chunk_id': 'b', 'distance': 1.0, 'cosine_similarity': None, 'euclidean_distance': 1.0,
    }
    assert body['diagnostics']['reference'] == {'cosine_similarity': -1.0, 'euclidean_distance': 2.0}
    assert [entry.args for entry in embed.call_args_list] == [('question',), ('gold',)]


@pytest.mark.parametrize('fields, pointer', [
    ({'include_distances': 1}, '/include_distances'),
    ({'include_query_vector': 'true'}, '/include_query_vector'),
    ({'reference_text': ' '}, '/reference_text'),
    ({'reference_text': 'gold', 'vector': [1.] * 1024}, '/reference_text'),
])
def test_invalid_diagnostics_options_are_rejected_before_provider_access(monkeypatch, fields, pointer):
    post = Mock()
    monkeypatch.setattr("requests.post", post)
    result = rag_app.app.test_client().post('/evaluate/retrieve', json={'query': 'q', **fields})
    assert result.status_code == 400
    assert result.json['stage'] == 'validation'
    assert result.json['errors'][0]['pointer'] == pointer
    post.assert_not_called()


@pytest.mark.parametrize('stored_vector', [None, json.dumps([1.] + [0.] * 1023),
                                          [True] + [0.] * 1023, [1.0]])
def test_retrieval_diagnostics_reject_invalid_stored_vectors(monkeypatch, stored_vector):
    monkeypatch.setattr(embedding, 'generate_embedding', Mock(return_value=(np.array([1.] + [0.] * 1023), {})))
    monkeypatch.setattr(retrieval, 'retrieve_hits', Mock(return_value=[
        {'chunk_id': 'c', 'chunktext': 'text', 'vector': stored_vector, 'distance': 0},
    ]))
    result = rag_app.app.test_client().post('/evaluate/retrieve', json={'query': 'q', 'include_distances': True})
    assert result.status_code == 502
    assert result.json['type'] == 'urn:rag:problem:upstream-invalid-response'
    assert result.json['stage'] == 'retrieval'


@pytest.mark.parametrize('template', ['{unknown}', '{context.__class__}', '{context!r}', '{'])
def test_evaluate_prompt_template_validation(monkeypatch, template):
    post = Mock()
    monkeypatch.setattr("requests.post", post)
    response = rag_app.app.test_client().post('/evaluate/generate', json={
        'query':'q','results':[], 'user_prompt':template})
    assert response.status_code == 400
    post.assert_not_called()


def test_rag_actuator_exposes_configured_models_without_provider_calls(monkeypatch):
    get = Mock(side_effect=AssertionError("health and info must not call providers"))
    monkeypatch.setattr("requests.get", get)
    client = rag_app.app.test_client()

    response = client.get("/actuator/health")
    assert response.status_code == 200
    assert response.json == {"status": "UP"}
    assert client.get("/actuator/info").json["configuredModels"] == {
        "embedding": embedding.EMBEDDING_MODEL_NAME,
        "answer": generation.ANSWER_MODEL_NAME,
        "reranker": reranking.RERANKER_MODEL,
    }
    assert client.get("/actuator/health/liveness").status_code == 404
    assert client.get("/actuator/health/readiness").status_code == 404
    get.assert_not_called()


def test_actuator_discovers_supported_routes():
    response = rag_app.app.test_client().get("/actuator", base_url="http://rag-api:5600")

    assert response.status_code == 200
    assert response.json == {"_links": {
        "self": {"href": "http://rag-api:5600/actuator", "templated": False},
        "health": {"href": "http://rag-api:5600/actuator/health", "templated": False},
        "info": {"href": "http://rag-api:5600/actuator/info", "templated": False},
    }}


@pytest.mark.parametrize("path", ["/actuator", "/actuator/health", "/actuator/info"])
def test_actuator_negotiates_response_media_type(path):
    client = rag_app.app.test_client()
    vendor_json = "application/vnd.spring-boot.actuator.v3+json"
    for accept, expected in (
        ("*/*", vendor_json),
        (vendor_json, vendor_json),
        ("application/json", "application/json"),
        (f"{vendor_json};q=0.1, application/json;q=0.8", "application/json"),
    ):
        response = client.get(path, headers={"Accept": accept})
        assert response.status_code == 200
        assert response.mimetype == expected
        assert "Accept" in response.vary

    assert client.get(path, headers={"Accept": "text/html"}).status_code == 406


def test_actuator_maps_unknown_status_and_omits_missing_build_time(monkeypatch):
    from flask import Flask

    from rag_common.health import install_actuator

    monkeypatch.delenv("RAG_BUILD_TIME", raising=False)
    app = Flask(__name__)
    install_actuator(app, status=lambda: "UNKNOWN", info=dict)
    client = app.test_client()

    response = client.get("/actuator/health")
    assert response.status_code == 200
    assert response.json == {"status": "UNKNOWN"}
    assert client.get("/actuator/info").json == {}


def test_health_bounds_wait_and_shares_running_check(monkeypatch):
    from threading import Event

    from flask import Flask

    from rag_common.health import install_actuator

    release = Event()
    started = Event()
    finished = Event()

    def blocked_check():
        started.set()
        try:
            return release.wait(5)
        finally:
            finished.set()

    app = Flask(__name__)
    check = Mock(side_effect=blocked_check)
    monkeypatch.setenv("RAG_BUILD_TIME", "2026-11-27T14:20:00+00:00")
    install_actuator(app, check=check, info=dict, timeout=0.05)

    client = app.test_client()
    try:
        for _ in range(2):
            response = client.get("/actuator/health")
            assert response.status_code == 503
            assert response.json == {"status": "DOWN"}
            assert not finished.is_set()
        assert started.wait(1)
        check.assert_called_once()
        assert client.get("/actuator/info").json == {"build": {"time": "2026-11-27T14:20:00+00:00"}}
    finally:
        release.set()
        assert finished.wait(1)



@pytest.mark.parametrize("model", [None, "other"])
@pytest.mark.parametrize("path", ["/process", "/evaluate/generate", "/evaluate/rerank"])
def test_rag_rejects_unconfirmed_provider_model(monkeypatch, model, path):
    rows = [{"chunk_id": "c", "chunktext": "Rome"}]
    monkeypatch.setattr(embedding, "generate_embedding", Mock(return_value=[1]))
    monkeypatch.setattr(retrieval, "retrieve_hits", Mock(return_value=rows))
    body = {"response": "Rome", "ranked_documents": [{"original_index": 0, "score": 1}]}
    if model is not None:
        body["model"] = model
    monkeypatch.setattr(rag_app, "upstream_post", Mock(
        return_value=Mock(status_code=200, json=Mock(return_value=body)),
    ))
    response = rag_app.app.test_client().post(path, json={"query": "q", "results": rows})
    assert response.status_code == 502
    assert response.json["stage"] == ("reranking" if path.endswith("rerank") else "generation")


def test_evaluate_rerank_preserves_blank_documents_at_service_boundary(monkeypatch):
    from reranker import app as reranker_service

    texts = ["Rome", "", " 	"]
    model = Mock()
    model.predict.return_value = [0.2, 0.1, 0.9]
    monkeypatch.setattr(reranker_service, "load_model", Mock(return_value=model))

    def post(url, payload, stage):
        response = reranker_service.app.test_client().post("/rerank", json=payload)
        return Mock(status_code=response.status_code, json=Mock(return_value=response.json))

    monkeypatch.setattr(rag_app, "upstream_post", post)
    response = rag_app.app.test_client().post("/evaluate/rerank", json={
        "query": "q", "top_k": 3,
        "results": [{"chunk_id": str(i), "chunktext": text} for i, text in enumerate(texts)],
    })
    assert response.status_code == 200
    model.predict.assert_called_once_with([["q", text] for text in texts])
    ranked = response.json["results"]
    assert [row["original_index"] for row in ranked] == [2, 0, 1]
    assert [row["chunktext"] for row in ranked] == [texts[i] for i in [2, 0, 1]]
