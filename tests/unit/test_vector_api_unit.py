"""Unit tests for Vector API route logic with a mocked PostgreSQL pool."""

import importlib.util
from pathlib import Path
import sys
import types
from unittest.mock import MagicMock

import pytest

@pytest.fixture
def vector_module(monkeypatch):
    class DatabaseError(Exception):
        pgcode = None

    class OperationalError(DatabaseError):
        pass

    def no_database_pool(**kwargs):
        raise OperationalError("unit test has no database")

    psycopg2_stub = types.ModuleType("psycopg2")
    psycopg2_stub.Error = DatabaseError
    psycopg2_stub.OperationalError = OperationalError
    psycopg2_stub.pool = types.SimpleNamespace(ThreadedConnectionPool=no_database_pool)
    monkeypatch.setitem(sys.modules, "psycopg2", psycopg2_stub)
    module_name = "vector_app_under_test"
    app_path = Path(__file__).resolve().parents[2] / "Vector" / "app.py"
    monkeypatch.syspath_prepend(str(app_path.parent))
    monkeypatch.delitem(sys.modules, "vector_business", raising=False)
    spec = importlib.util.spec_from_file_location(module_name, app_path)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, module_name, module)
    try:
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.modules.pop("vector_business", None)


@pytest.fixture
def database(monkeypatch, vector_module):
    cursor = MagicMock()
    cursor.__enter__.return_value = cursor
    cursor.description = [(name,) for name in ("id", "chunk_id", "embedding_set_id", "vector", "chunktext", "distance")]
    connection = MagicMock()
    connection.closed = False
    connection.cursor.return_value = cursor
    pool = MagicMock()
    pool.getconn.return_value = connection
    monkeypatch.setitem(vars(vector_module.vector_business), "db_pool", pool)
    return vector_module, pool, connection, cursor


@pytest.mark.parametrize("method,path,payload", [
    ("GET", "/chunks", None),
    ("GET", "/chunks/rome-1", None),
    ("GET", "/find", None),
    ("POST", "/search", {"vector": [1.0] * 1024}),
    ("POST", "/vectors", {"chunk_id": "rome-1", "chunktext": "Rome", "vector": [1.0] * 1024}),
    ("DELETE", "/chunks", {"document_id": "rome", "from": 1}),
])
@pytest.mark.parametrize("failure_point", ["execute", "commit"])
def test_vector_database_connection_loss_returns_503(database, method, path, payload, failure_point):
    module, pool, connection, cursor = database
    cursor.fetchone.return_value = (1,)
    target = cursor.execute if failure_point == "execute" else connection.commit
    target.side_effect = module.vector_business.OperationalError("private database details")
    if method == "GET":
        response = module.app.test_client().open(path, method=method, query_string={"embedding_set_id": "set",
                                                                                   "query": "Rome"})
    else:
        response = module.app.test_client().open(path, method=method, json={**payload, "embedding_set_id": "set"})

    assert response.status_code == 503
    assert response.json["type"] == "urn:rag:problem:dependency-unavailable"
    assert "private database details" not in response.text
    target.assert_called_once()
    connection.rollback.assert_called_once()
    pool.putconn.assert_called_once_with(connection, close=True)


def test_vector_info_omits_sets_until_schema_exists(database):
    module, _, connection, cursor = database
    error = module.vector_business.psycopg2.Error("missing vectors")
    error.pgcode = "42P01"
    cursor.execute.side_effect = error
    client = module.app.test_client()

    response = client.get("/actuator/info")

    assert response.status_code == 200
    assert response.json["database"] == {"poolInitialized": True}
    assert "embeddingSetIds" not in response.json
    connection.rollback.assert_called_once()
    assert client.get("/actuator/health").status_code == 503
    cursor.execute.side_effect = None
    cursor.fetchall.return_value = [("set",)]
    assert client.get("/actuator/info").json["embeddingSetIds"] == ["set"]
    assert client.get("/actuator/health").status_code == 200


def test_count_chunks_uses_embedding_filter_and_returns_count(database):
    vector_app, pool, connection, cursor = database
    cursor.fetchone.return_value = (7,)

    response = vector_app.app.test_client().get("/chunks?embedding_set_id=embed-a")

    assert response.status_code == 200
    assert response.get_json() == {"chunks": 7}
    assert cursor.execute.call_args_list[0].args[1] == ("embed-a",)
    assert "WHERE embedding_set_id = %s" in cursor.execute.call_args_list[0].args[0]
    pool.putconn.assert_called_once_with(connection)


def test_missing_chunk_returns_404_after_read_transaction_commits(database):
    vector_app, pool, connection, cursor = database
    cursor.fetchone.return_value = None

    response = vector_app.app.test_client().get("/chunks/missing?embedding_set_id=embed-a")

    assert response.status_code == 404
    assert response.mimetype == "application/problem+json"
    assert response.get_json()["type"] == "urn:rag:problem:not-found"
    assert cursor.execute.call_args.args[1] == ("missing", "embed-a")
    connection.commit.assert_called_once()
    connection.rollback.assert_not_called()
    pool.putconn.assert_called_once_with(connection)


def test_search_uses_cosine_operator_and_filter_parameters(database):
    vector_app, pool, connection, cursor = database
    stored_vector = [1.0] + [0.0] * 1023
    cursor.fetchall.return_value = [(1, "chunk-1", "embed-a", stored_vector, "text", -0.9)]

    response = vector_app.app.test_client().post("/search", json={
        "vector": [0.9, 0.1] + [0.0] * 1022, "embedding_set_id": "embed-a", "metric": "cosine", "num_results": 4,
        "include_vector": True,
    })

    assert response.status_code == 200
    assert response.get_json() == [{
        "id": 1, "chunk_id": "chunk-1", "embedding_set_id": "embed-a",
        "vector": stored_vector, "chunktext": "text", "distance": -0.9,
    }]
    sql, parameters = cursor.execute.call_args_list[0].args
    assert "vector <=> %s::VECTOR" in sql
    assert "vector::text::json AS vector" in sql
    assert "WHERE embedding_set_id = %s" in sql
    assert parameters == ([0.9, 0.1] + [0.0] * 1022, "embed-a", [0.9, 0.1] + [0.0] * 1022, 4)
    pool.putconn.assert_called_once_with(connection)


@pytest.mark.parametrize("include", [{}, {"include_vector": False}])
def test_search_omits_vector_projection_by_default(database, include):
    module, _, _, cursor = database
    cursor.description = [(key,) for key in ("id", "chunk_id", "embedding_set_id", "chunktext", "distance")]
    cursor.fetchall.return_value = [(1, "c", "set", "text", 0.0)]
    response = module.app.test_client().post("/search", json={
        "embedding_set_id": "set", "vector": [1.0] * 1024, **include,
    })
    assert response.status_code == 200
    assert response.json == [{"id": 1, "chunk_id": "c", "embedding_set_id": "set",
                              "chunktext": "text", "distance": 0.0}]
    sql = cursor.execute.call_args.args[0]
    assert "chunktext," in sql
    assert ", vector" not in sql


def test_search_returns_empty_list_when_set_has_no_hits(database):
    module, _, _, cursor = database
    cursor.fetchall.return_value = []

    response = module.app.test_client().post("/search", json={
        "embedding_set_id": "empty-set", "vector": [1.0] * 1024,
    })

    assert response.status_code == 200
    assert response.get_json() == []


def test_search_only_serializes_public_fields(database):
    module, _, _, cursor = database
    cursor.description = [(key,) for key in (
        "id", "chunk_id", "embedding_set_id", "chunktext", "distance", "internal",
    )]
    cursor.fetchall.return_value = [(1, "c", "set", "text", 0.0, "private")]

    response = module.app.test_client().post("/search", json={
        "embedding_set_id": "set", "vector": [1.0] * 1024,
    })

    assert response.status_code == 200
    assert response.json == [{"id": 1, "chunk_id": "c", "embedding_set_id": "set",
                              "chunktext": "text", "distance": 0.0}]


def test_api_reports_unavailable_database_pool(vector_module, monkeypatch):
    monkeypatch.setitem(vars(vector_module.vector_business), "db_pool", None)

    response = vector_module.app.test_client().get("/chunks")

    assert response.status_code == 503
    assert response.json["type"] == "urn:rag:problem:dependency-unavailable"


def test_search_rejects_unsupported_metric_without_database_call(database):
    vector_app, pool, _, _ = database
    response = vector_app.app.test_client().post("/search", json={"vector": [1, 0], "metric": "inner_product", "embedding_set_id": "set-a"})
    assert response.status_code == 400
    pool.getconn.assert_not_called()


@pytest.mark.parametrize("path, metric, vector", [
    ("/vectors", None, [0.0] * 1024),
    ("/vectors", "euclidean", [0.0] * 1024),
    ("/vectors", None, [1e-100] * 1024),
    ("/vectors", None, [1e100] + [0.0] * 1023),
    ("/vectors", None, [1.0] * 1023),
    ("/search", "cosine", [0.0] * 1024),
    ("/search", "cosine", [1e-100] * 1024),
    ("/search", "euclidean", [1e100] + [0.0] * 1023),
    ("/search", "euclidean", [1.0] * 1023),
])
def test_invalid_vectors_are_rejected_before_sql(database, path, metric, vector):
    module, pool, _, _ = database
    data = {"embedding_set_id": "set", "chunk_id": "c", "chunktext": "Rom", "vector": vector}
    if metric is not None:
        data["metric"] = metric

    response = module.app.test_client().post(path, json=data)

    assert response.status_code == 400
    assert response.json["errors"][0]["pointer"] == "/vector"
    pool.getconn.assert_not_called()


def test_vector_length_validation_can_use_other_dimensions():
    from rag_common.vector_contract import VectorInputError, parse_vector

    assert parse_vector([1.0, 1e-100], dimensions=2, require_nonzero=True) == [1.0, 0.0]
    with pytest.raises(VectorInputError, match="genau 3"):
        parse_vector([1.0, 0.0], dimensions=3)

def test_find_chunks_uses_parameterized_ilike_query(database):
    vector_app, pool, connection, cursor = database
    cursor.fetchall.return_value = [("chunk-1",), ("chunk-2",)]
    response = vector_app.app.test_client().get("/find?query=%25rome%25&embedding_set_id=set-a")
    assert response.status_code == 200
    assert response.get_json() == {"chunk_ids": ["chunk-1", "chunk-2"]}
    assert cursor.execute.call_args_list[0].args == (
        "SELECT chunk_id FROM vectors WHERE embedding_set_id = %s AND chunktext ILIKE %s",
        ("set-a", "%rome%"),
    )
    pool.putconn.assert_called_once_with(connection)


def test_api_recovers_when_database_becomes_available(vector_module, monkeypatch):
    client = vector_module.app.test_client()
    assert client.get("/chunks").status_code == 503
    cursor = MagicMock()
    cursor.__enter__.return_value = cursor
    cursor.fetchone.return_value = (7,)
    connection = MagicMock()
    connection.closed = False
    connection.cursor.return_value = cursor
    recovered_pool = MagicMock()
    recovered_pool.getconn.return_value = connection
    factory = MagicMock(return_value=recovered_pool)
    monkeypatch.setitem(vars(vector_module.vector_business.pool), "ThreadedConnectionPool", factory)
    response = client.get("/chunks")
    assert response.status_code == 200
    assert response.get_json() == {"chunks": 7}
    assert client.get("/chunks").status_code == 200
    factory.assert_called_once()

@pytest.mark.parametrize("path,method", [
    ("/chunks/c", "get"), ("/find", "get"), ("/vectors", "post"), ("/chunks", "delete"), ("/search", "post"),
])
def test_legacy_embedding_does_not_satisfy_required_set_id(database, path, method):
    module, pool, _, _ = database
    client = module.app.test_client()
    fields = {"embedding": "b", "query": "rom", "chunk_id": "c", "document_id": "rom",
              "from": 1, "vector": [1] * 1024}
    response = getattr(client, method)(path, **({"query_string": fields} if method == "get" else {"json": fields}))
    assert response.status_code == 400
    location = {"parameter": "embedding_set_id"} if method == "get" else {"pointer": "/embedding_set_id"}
    assert response.get_json()["errors"][0].items() >= location.items()
    pool.getconn.assert_not_called()


@pytest.mark.parametrize("set_id", [None, "chosen"])
def test_count_ignores_legacy_embedding_query_parameter(vector_module, monkeypatch, set_id):
    count = MagicMock(return_value=7)
    monkeypatch.setitem(vars(vector_module.vector_business), "count_stored_chunks", count)
    fields = {"embedding": "old"}
    if set_id is not None:
        fields["embedding_set_id"] = set_id
    response = vector_module.app.test_client().get("/chunks", query_string=fields)
    assert response.status_code == 200
    assert response.get_json() == {"chunks": 7}
    count.assert_called_once_with(set_id)


def test_search_ignores_legacy_embedding_body_field(vector_module, monkeypatch):
    search = MagicMock(return_value=[])
    monkeypatch.setitem(vars(vector_module.vector_business), "search_vector_hits", search)
    response = vector_module.app.test_client().post("/search", json={
        "embedding": "old", "embedding_set_id": "chosen", "vector": [1] * 1024,
    })
    assert response.status_code == 200
    search.assert_called_once()
    assert search.call_args.kwargs["embedding_set_id"] == "chosen"


def test_write_uses_set_id_database_column(database):
    module, _, connection, cursor = database
    chunktext = " \r\nRom\n "
    response = module.app.test_client().post(
        "/vectors", json={"chunk_id": "c", "embedding_set_id": "set", "vector": [1] * 1024, "chunktext": chunktext},
    )
    assert response.status_code == 201
    assert "embedding_set_id" in cursor.execute.call_args.args[0]
    assert cursor.execute.call_args.args[1][:2] == ("c", "set")
    assert cursor.execute.call_args.args[1][3] == chunktext
    connection.commit.assert_called_once()


@pytest.mark.parametrize("fields", [{}, {"chunktext": None}, {"chunktext": ""}, {"chunktext": "   "},
                                    {"chunktext": " \n\r "}, {"chunktext": 1},
                                    {"chunktext": "\t"}, {"chunktext": " \t\r\n\v\f"},
                                    {"chunktext": "\u00a0\u2003\u3000"}])
def test_invalid_chunktext_rejected_before_sql(database, fields):
    module, pool, _, _ = database
    response = module.app.test_client().post("/vectors", json={
        "chunk_id": "c", "embedding_set_id": "set", "vector": [1] * 1024, **fields,
    })
    assert response.status_code == 400
    pool.getconn.assert_not_called()


@pytest.mark.parametrize("failure", ["sql", "commit", "rollback", "return"])
def test_transaction_cleanup(database, failure):
    module, pool, conn, cursor = database
    cursor.fetchone.return_value = (1,)
    original = RuntimeError("original")
    if failure in ("sql", "rollback"):
        cursor.execute.side_effect = original
    if failure == "commit":
        conn.commit.side_effect = original
    if failure == "rollback":
        conn.rollback.side_effect = RuntimeError("cleanup")
    if failure == "return":
        pool.putconn.side_effect = RuntimeError("return")
    response = module.app.test_client().get("/chunks")
    assert response.status_code == (503 if failure == "return" else 500)
    if failure != "return":
        conn.rollback.assert_called_once()
    if failure == "rollback":
        pool.putconn.assert_called_once_with(conn, close=True)
    if failure == "return":
        conn.close.assert_called_once()


def test_pool_exhaustion_is_503(database):
    module, pool, conn, cursor = database
    pool.getconn.side_effect = RuntimeError("exhausted")
    assert module.app.test_client().get("/chunks").status_code == 503
    pool.putconn.assert_not_called()


def test_read_commits(database):
    module, pool, conn, cursor = database
    cursor.fetchone.return_value = (1,)
    assert module.app.test_client().get("/chunks").status_code == 200
    conn.commit.assert_called_once()
    conn.rollback.assert_not_called()


def test_info_lists_embedding_sets(database):
    module, _, conn, cursor = database
    cursor.fetchall.return_value = [("embed-a",), ("embed-b",)]

    response = module.app.test_client().get("/actuator/info")

    assert response.status_code == 200
    assert response.json["database"] == {"poolInitialized": True}
    assert response.json["embeddingSetIds"] == ["embed-a", "embed-b"]
    cursor.execute.assert_called_once_with(
        "SELECT DISTINCT embedding_set_id FROM vectors ORDER BY embedding_set_id"
    )
    conn.commit.assert_called_once()


def test_info_reports_database_unavailability(vector_module):
    response = vector_module.app.test_client().get("/actuator/info")

    assert response.status_code == 200
    assert response.json["database"] == {"poolInitialized": False}
    assert "embeddingSetIds" not in response.json


def test_readiness_uses_transaction(database):
    module, pool, conn, cursor = database
    assert module.app.test_client().get("/actuator/health").status_code == 200
    conn.commit.assert_called_once()


def test_readiness_translates_schema_failure(database):
    module, _, conn, cursor = database
    cursor.execute.side_effect = RuntimeError("private database error")
    response = module.app.test_client().get("/actuator/health")
    assert response.status_code == 503
    assert response.mimetype == "application/vnd.spring-boot.actuator.v3+json"
    assert response.json["status"] == "DOWN"
    conn.rollback.assert_called_once()


def test_initializing_request_does_not_wait_for_lock(vector_module):
    vector_module.vector_business.pool_init_lock.acquire()
    try:
        assert vector_module.app.test_client().get("/actuator/health").status_code == 503
    finally:
        vector_module.vector_business.pool_init_lock.release()
