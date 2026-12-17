"""Cross-service RFC 9457 and validation regression tests."""
import io
import json
import logging
from unittest.mock import Mock
from uuid import UUID

import pytest
import requests
from flask import Flask
from rag import app as rag, embedding, retrieval, transport
from rag import ollama_endpoint
from reranker import app as reranker
from rag_common.api_logging import ApiLogFormatter, logger
from rag_common.http_errors import install
from test_vector_api_unit import vector_module, database


def problem(response, status, kind):
    assert response.status_code == status
    assert response.mimetype == 'application/problem+json'
    body = response.json
    assert body['status'] == status
    assert body['type'] == kind
    assert 'error' not in body
    assert isinstance(body['title'], str) and body['title']
    assert isinstance(body['detail'], str)
    UUID(body['instance'].removeprefix('urn:uuid:'))
    assert body['request_id'] == response.headers['X-Request-ID']
    assert type(body['retryable']) is bool
    return body


@pytest.fixture
def api_log_stream(caplog):
    original_handlers = logger.handlers

    def capture(service):
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.setFormatter(ApiLogFormatter(service))
        logger.handlers = [handler]
        caplog.set_level(logging.INFO, logger=logger.name)
        return stream

    try:
        yield capture
    finally:
        logger.handlers = original_handlers


@pytest.mark.parametrize("service", ["rag-api", "vector-api", "reranker"])
def test_api_access_log_uses_request_id_and_omits_query_string(service, vector_module, api_log_stream):
    app = {"rag-api": rag.app, "vector-api": vector_module.app, "reranker": reranker.app}[service]
    stream = api_log_stream(service)
    response = app.test_client().get("/actuator?query=private-question", headers={"X-Request-ID": "access-test"})

    assert response.status_code == 200
    entry = json.loads(stream.getvalue())
    assert entry["event"] == "http_request"
    assert entry["service"] == service
    assert entry["request_id"] == response.headers["X-Request-ID"] == "access-test"
    assert entry["route"] == "/actuator"
    assert entry["status"] == 200
    assert entry["duration_ms"] >= 0
    assert "private-question" not in stream.getvalue()


def test_process_logs_ollama_candidates_and_safe_probe_causes(monkeypatch, api_log_stream):
    stream = api_log_stream("rag-api")
    monkeypatch.delenv("OLLAMA_BASE_URL", raising=False)
    monkeypatch.setattr(ollama_endpoint, "wsl_gateways", lambda: ["172.24.64.1"])
    opener = Mock()
    opener.open.side_effect = [ConnectionRefusedError(111, "private socket text"), io.BytesIO(b"private body")]
    monkeypatch.setattr(ollama_endpoint.urllib.request, "build_opener", lambda *args: opener)
    resolver = ollama_endpoint.resolve_ollama_base_url
    resolver.cache_clear()
    try:
        response = rag.app.test_client().post(
            "/process", json={"query": "private question"}, headers={"X-Request-ID": "ollama-probes"},
        )
    finally:
        resolver.cache_clear()

    body = problem(response, 503, "urn:rag:problem:dependency-unavailable")
    assert body["detail"] == "Ollama ist nicht erreichbar."
    failure, access = map(json.loads, stream.getvalue().splitlines())
    assert failure["event"] == "ollama_discovery_failed"
    assert failure["request_id"] == access["request_id"] == body["request_id"] == "ollama-probes"
    assert failure["stage"] == "embedding"
    assert failure["problem_type"] == "dependency-unavailable"
    assert [(probe["candidate"], probe["reason"]) for probe in failure["probes"]] == [
        (ollama_endpoint.DEFAULT_URL, "ConnectionRefusedError"),
        ("http://172.24.64.1:11434", "invalid_json"),
    ]
    assert failure["probes"][0]["errno"] == 111
    assert "private" not in stream.getvalue()
    assert ollama_endpoint.DEFAULT_URL not in response.get_data(as_text=True)


def test_process_correlates_retry_and_final_dependency_failure(monkeypatch, caplog):
    request_id = 'ts36-request'
    post = Mock(side_effect=requests.Timeout('provider details'))
    monkeypatch.setattr('rag.embedding.resolve_ollama_base_url', lambda: 'http://ollama')
    monkeypatch.setattr('requests.post', post)
    monkeypatch.setattr(transport.time, 'sleep', Mock())

    response = rag.app.test_client().post('/process', json={'query': 'q'},
                                         headers={'X-Request-ID': request_id})

    body = problem(response, 504, 'urn:rag:problem:dependency-timeout')
    assert body['request_id'] == request_id
    assert post.call_count == 2
    assert all(call.kwargs['headers'] == {'X-Request-ID': request_id} for call in post.call_args_list)
    assert [message.split(' duration_ms=')[0] for message in caplog.messages] == [
        'upstream_retry service=rag request_id=ts36-request stage=embedding '
        'problem_type=dependency-timeout attempt=1',
        f'dependency_failure service={rag.app.name} request_id=ts36-request stage=embedding '
        'problem_type=dependency-timeout',
    ]


@pytest.mark.parametrize("stage,path,attempts", [
    ("embedding", "/process", 2),
    ("embedding", "/evaluate/retrieve", 2),
    ("retrieval", "/process", 2),
    ("retrieval", "/evaluate/retrieve", 2),
    ("reranking", "/process", 2),
    ("reranking", "/evaluate/rerank", 2),
    ("generation", "/process", 1),
    ("generation", "/evaluate/generate", 1),
])
def test_rag_http_upstream_timeout(monkeypatch, stage, path, attempts):
    vector = [1.0] + [0.0] * 1023
    hit = {"chunk_id": "c", "chunktext": "Text", "distance": 0.0,
           "embedding_set_id": "test-set"}
    monkeypatch.setattr("rag.embedding.resolve_ollama_base_url", lambda: "http://ollama")
    monkeypatch.setattr("rag.generation.resolve_ollama_base_url", lambda: "http://ollama")
    monkeypatch.setattr("rag.transport.time.sleep", Mock())
    replies = {
        "embed": ("embedding", {"embeddings": [vector]}),
        "search": ("retrieval", [hit]),
        "rerank": ("reranking", {"model": "ranker", "ranked_documents": [
            {"original_index": 0, "score": 1.0},
        ]}),
        "generate": ("generation", {}),
    }

    def send(url, **kwargs):
        operation, payload = replies[url.rsplit("/", 1)[-1]]
        if operation == stage:
            raise requests.ReadTimeout("private timeout details")
        return Mock(status_code=200, json=Mock(return_value=payload))

    post = Mock(side_effect=send)
    monkeypatch.setattr("requests.post", post)
    response = rag.app.test_client().post(path, headers={"X-Request-ID": "timeout-case"}, json={
        "query": "q", "embedding_set_id": "test-set", "results": [hit], "top_k": 1, "reranker": "ranker",
    })

    body = problem(response, 504, "urn:rag:problem:dependency-timeout")
    assert body["stage"] == stage
    assert body["request_id"] == response.headers["X-Request-ID"] == "timeout-case"
    assert body["retryable"] is (stage != "generation")
    assert "private timeout details" not in response.text
    assert sum(replies[call.args[0].rsplit("/", 1)[-1]][0] == stage
               for call in post.call_args_list) == attempts


@pytest.mark.parametrize("path,payload,status,upstream_type,upstream_id,expected_type", [
    ("/evaluate/retrieve", {}, 404, None, None, "model-unavailable"),
    ("/evaluate/retrieve", {}, 404, None, "route-response", "dependency-unavailable"),
    ("/evaluate/retrieve", {"vector": [1.0] + [0.0] * 1023}, 503,
     "dependency-unavailable", "vector-response", "dependency-unavailable"),
    ("/evaluate/rerank", {"top_k": 1}, 503, "model-unavailable", "ranker-response", "model-unavailable"),
    ("/evaluate/generate", {}, 404, None, "ollama-response", "model-unavailable"),
])
def test_rag_logs_safe_upstream_failure_metadata(
    monkeypatch, caplog, path, payload, status, upstream_type, upstream_id, expected_type,
):
    monkeypatch.setattr("rag.embedding.resolve_ollama_base_url", lambda: "http://ollama")
    monkeypatch.setattr("rag.generation.resolve_ollama_base_url", lambda: "http://ollama")
    body = {"detail": "private provider detail"}
    if status == 404 and expected_type == "model-unavailable":
        body["error"] = "model 'private-provider-model' not found, try pulling it first"
    if upstream_type:
        body["type"] = f"urn:rag:problem:{upstream_type}"
    post = Mock(return_value=Mock(status_code=status, json=Mock(return_value=body),
                                  headers={"X-Request-ID": upstream_id} if upstream_id else {}))
    monkeypatch.setattr("requests.post", post)

    response = rag.app.test_client().post(path, headers={"X-Request-ID": "client-request"}, json={
        "query": "q", "results": [{"chunk_id": "c", "chunktext": "Text"}], **payload,
    })

    assert problem(response, 503, f"urn:rag:problem:{expected_type}")["request_id"] == "client-request"
    fields, = [record.api_fields for record in caplog.records
               if getattr(record, "api_fields", {}).get("event") == "dependency_failure"]
    assert fields["upstream_status"] == status
    assert fields.get("upstream_request_id") == upstream_id
    assert fields.get("upstream_problem_type") == body.get("type")
    diagnostics = response.text + caplog.text + str(fields)
    assert "private provider detail" not in diagnostics
    assert "private-provider-model" not in diagnostics
    post.assert_called_once()


@pytest.mark.parametrize("path", ["/vectors", "/search", "/evaluate/retrieve"])
def test_vector_list_strings_are_rejected_before_io(vector_module, monkeypatch, path):
    initialize = Mock()
    embed = Mock()
    search = Mock()
    monkeypatch.setitem(vars(vector_module.vector_business), "ensure_db_pool", initialize)
    monkeypatch.setattr(embedding, "generate_embedding", embed)
    monkeypatch.setattr(retrieval, "retrieve_hits", search)
    service = rag if path == "/evaluate/retrieve" else vector_module
    response = service.app.test_client().post(path, json={
        "query": "q", "embedding_set_id": "set", "chunk_id": "c", "chunktext": "Text",
        "vector": json.dumps([1.0] + [0.0] * 1023),
    })
    body = problem(response, 400, "urn:rag:problem:invalid-request")
    assert body["errors"] == [{"pointer": "/vector", "detail": body["detail"]}]
    initialize.assert_not_called()
    embed.assert_not_called()
    search.assert_not_called()


@pytest.mark.parametrize('payload', [None, [], 123, {}, {'query': ' '}, {'query': 3},
    {'query': 'q', 'metric': []}, {'query': 'q', 'metric': 'bad'},
    *[{'query': 'q', 'num_results': x} for x in [True, 0, -1, 101, '2', 1.5]],
    {'query': 'q', 'embedding_set_id': None}, {'query': 'q', 'embedding_set_id': ' '}])
def test_rag_validation_precedes_embedding(monkeypatch, payload):
    embed = Mock()
    monkeypatch.setattr(embedding, 'generate_embedding', embed)
    response = rag.app.test_client().post('/process', json=payload)
    assert problem(response, 400, 'urn:rag:problem:invalid-request')['stage'] == 'validation'
    embed.assert_not_called()


@pytest.mark.parametrize('path', ['/process', '/evaluate/retrieve', '/evaluate/rerank', '/evaluate/generate'])
@pytest.mark.parametrize('set_options', [{}, {'embedding_set_id': 'chosen'}])
def test_rag_ignores_removed_set_alias(monkeypatch, path, set_options):
    query_vector = object()
    search = Mock(return_value=[])
    monkeypatch.setattr(embedding, 'embed_query', Mock(return_value=(query_vector, None)))
    monkeypatch.setattr(retrieval, 'retrieve_hits', search)
    response = rag.app.test_client().post(path, json={
        'query': 'q', 'results': [], 'filter': 'old', **set_options,
    })
    assert response.status_code == 200
    if path in ('/process', '/evaluate/retrieve'):
        search.assert_called_once()
        assert search.call_args.args[1] == set_options.get('embedding_set_id', rag.EMBEDDING_SET_ID)
    else:
        search.assert_not_called()


@pytest.mark.parametrize('payload', [123, {}, {'query': ' ', 'documents': []},
    {'query': 'q', 'documents': None},
    {'query': 'q', 'documents': [False]}, {'query': 'q', 'documents': [], 'model': None}])
def test_reranker_validation_precedes_loading(monkeypatch, payload):
    load = Mock()
    monkeypatch.setattr(reranker, 'load_model', load)
    problem(reranker.app.test_client().post('/rerank', json=payload), 400, 'urn:rag:problem:invalid-request')
    load.assert_not_called()


@pytest.mark.parametrize('path,method,payload', [
    ('/vectors', 'post', {}), ('/vectors', 'post', {'chunk_id': 4}),
    ('/chunks', 'delete', {}), ('/search', 'post', {'embedding_set_id': 'set-a', 'vector': [1]}),
    ('/search', 'post', {'embedding_set_id': 'set-a', 'vector': [1]*1024, 'num_results': 'abc'}),
    ('/search', 'post', {'embedding_set_id': 'set-a', 'vector': [1]*1024, 'metric': {}}),
    ('/search', 'post', {'embedding_set_id': 'set-a', 'vector': [float('nan')]*1024}),
    ('/search', 'post', {'embedding_set_id': 'set-a', 'vector': [True]*1024}),
    ('/search', 'post', {'embedding_set_id': 'set-a', 'vector': [0]*1024, 'metric': 'cosine'}),
    ('/chunks?embedding_set_id=', 'get', None), ('/chunks/c?embedding_set_id=', 'get', None),
    ('/find', 'get', None),
    ('/chunks/c?embedding_set_id=set&include_vector=1', 'get', None),
    ('/search', 'post', {'embedding_set_id': 'set', 'vector': [1] * 1024, 'include_vector': 'true'}),
])
def test_vector_validation_precedes_pool_initialization(vector_module, monkeypatch, path, method, payload):
    initialize = Mock()
    monkeypatch.setitem(vars(vector_module.vector_business), "ensure_db_pool", initialize)
    response = getattr(vector_module.app.test_client(), method)(path, json=payload)
    assert problem(response, 400, 'urn:rag:problem:invalid-request')['stage'] == 'validation'
    initialize.assert_not_called()


@pytest.mark.parametrize("path,method,payload", [
    ("/chunks/c", "get", None),
    ("/find?query=rome", "get", None),
    ("/search", "post", {"vector": [1] * 1024}),
])
def test_vector_reads_require_set_before_database(vector_module, monkeypatch, path, method, payload):
    initialize = Mock()
    monkeypatch.setitem(vars(vector_module.vector_business), "ensure_db_pool", initialize)
    response = getattr(vector_module.app.test_client(), method)(path, json=payload)
    body = problem(response, 400, "urn:rag:problem:invalid-request")
    location = {"parameter": "embedding_set_id"} if method == "get" else {"pointer": "/embedding_set_id"}
    assert body["errors"] == [{**location, "detail": body["detail"]}]
    initialize.assert_not_called()


@pytest.mark.parametrize('path', ['/chunks?embedding_set_id=', '/chunks/c?embedding_set_id=', '/find'])
def test_invalid_vector_head_does_not_initialize_pool(vector_module, monkeypatch, path):
    initialize = Mock()
    monkeypatch.setitem(vars(vector_module.vector_business), "ensure_db_pool", initialize)

    response = vector_module.app.test_client().head(path)

    assert response.status_code == 400
    assert response.mimetype == 'application/problem+json'
    assert response.data == b''
    initialize.assert_not_called()


def test_invalid_requests_keep_field_locations_and_correlation(vector_module, monkeypatch):
    initialize = Mock()
    monkeypatch.setitem(vars(vector_module.vector_business), "ensure_db_pool", initialize)
    client = vector_module.app.test_client()
    headers = {'X-Request-ID': 'vector-validation'}
    cases = [
        (client.get('/find', headers=headers), 'parameter', 'query'),
        (client.post('/search', json={'metric': 'invalid', 'embedding_set_id': 'set-a'},
                     headers=headers), 'pointer', '/metric'),
    ]
    for response, location, field in cases:
        body = problem(response, 400, 'urn:rag:problem:invalid-request')
        assert body['stage'] == 'validation'
        assert body['request_id'] == 'vector-validation'
        assert body['errors'] == [{location: field, 'detail': body['detail']}]
    initialize.assert_not_called()


@pytest.mark.parametrize("fields", [
    {}, {"from": 0}, {"from": True}, {"from": 1.0}, {"from": 2, "to": 1},
    {"from": 1, "to": None}, {"from": 1, "to": "2"}, {"from": 1, "to": True},
    {"from": 1, "document_id": ""}, {"from": 1, "chunk_id": "rom-1"},
])
def test_delete_range_validation_precedes_pool_initialization(vector_module, monkeypatch, fields):
    initialize = Mock()
    monkeypatch.setitem(vars(vector_module.vector_business), "ensure_db_pool", initialize)
    response = vector_module.app.test_client().delete("/chunks", json={
        "embedding_set_id": "test", "document_id": "rom", **fields,
    })
    problem(response, 400, "urn:rag:problem:invalid-request")
    initialize.assert_not_called()


@pytest.mark.parametrize('module,path', [(rag, '/process'), (reranker, '/rerank')])
def test_malformed_json_and_http_errors(module, path):
    client = module.app.test_client()
    problem(client.post(path, data='{', content_type='application/json'), 400, 'urn:rag:problem:invalid-request')
    problem(client.get('/unknown'), 404, 'about:blank')
    response = client.get(path)
    problem(response, 405, 'about:blank')
    assert 'POST' in response.headers['Allow']


def test_internal_error_is_safe_and_correlated(monkeypatch, caplog):
    monkeypatch.setattr(embedding, 'generate_embedding', Mock(side_effect=RuntimeError('secret-password')))
    client = rag.app.test_client()
    first = client.post('/process', json={'query': 'q'}, headers={'X-Request-ID': 'test-123'})
    second = client.post('/process', json={'query': 'q'}, headers={'X-Request-ID': 'bad value'})
    body = problem(first, 500, 'urn:rag:problem:internal-error')
    assert body['request_id'] == 'test-123'
    assert 'secret-password' not in first.text
    assert 'secret-password' in caplog.text
    assert second.json['request_id'] != 'bad value'
    assert second.json['instance'] != body['instance']


def test_generic_http_handler_preserves_required_headers():
    from werkzeug.exceptions import Unauthorized
    app = Flask(__name__)
    install(app, default_stage='processing')
    @app.get('/auth')
    def auth():
        raise Unauthorized()
    problem(app.test_client().get('/auth'), 401, 'about:blank')
