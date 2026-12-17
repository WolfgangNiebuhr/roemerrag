"""Integration tests for PostgreSQL/pgvector and the Vector API."""

from pathlib import Path
import subprocess

from common import request
import pytest
from rag_common.rag_results import usable_hits


def vector(first):
    return [first] + [0.0] * 1023


@pytest.mark.podman
def test_chunktext_whitespace_contract(podman_stack, vector_url, test_id):
    command = ["podman", "exec", "-i", podman_stack["db_container"],
               "psql", "-XAt", "-v", "ON_ERROR_STOP=1", "-U", "admin", "-d", "vector_db"]
    # Compare each character removed by Python against the actual schema predicate.
    codepoints = [index for index in range(1, 0x110000) if chr(index).isspace()]
    values = ", ".join(map(str, codepoints))
    parity = subprocess.run(
        [*command, "-c", f"""
        DO $$
        DECLARE codepoint integer;
        BEGIN
            FOREACH codepoint IN ARRAY ARRAY[{values}] LOOP
                BEGIN
                    INSERT INTO vectors (chunk_id, embedding_set_id, chunktext)
                    VALUES ('{test_id}-1', '{test_id}', chr(codepoint));
                    RAISE EXCEPTION 'Whitespace code point % was accepted', codepoint;
                EXCEPTION WHEN check_violation THEN
                    NULL;
                END;
            END LOOP;
        END $$;
        """],
        text=True, capture_output=True, check=True,
    )
    assert parity.stdout.strip() == "DO"

    migration = (Path(__file__).resolve().parents[2] / "Vector/migrate_chunktext_nonblank.sql").read_text(
        encoding="utf-8",
    )
    # Apply the migration to a temporary table that represents the previous schema.
    old_schema = ("CREATE TEMP TABLE vectors (chunktext text NOT NULL, "
                  r"CONSTRAINT vectors_chunktext_nonblank CHECK (length(btrim(chunktext, E' \n\r')) > 0));")
    migrated = subprocess.run(
        command, input=f"{old_schema}\n{migration}\n"
        r"INSERT INTO vectors VALUES (U&'\0009\00a0');",
        text=True, capture_output=True,
    )
    assert migrated.returncode != 0
    assert 'violates check constraint "vectors_chunktext_nonblank"' in migrated.stderr

    payload = {"embedding_set_id": test_id, "chunk_id": f"{test_id}-1", "vector": vector(1)}
    for blank, sql_text in [("\t", r"E'\t'"), (" \t\r\n\v\f", r"U&' \0009\000d\000a\000b\000c'"),
                            ("\u00a0\u2003\u3000", r"U&'\00a0\2003\3000'")]:
        problem = request(vector_url, "/vectors", "POST", {**payload, "chunktext": blank}, 400)
        assert problem["errors"][0]["pointer"] == "/chunktext"
        rejected = subprocess.run(
            [*command, "-c", "BEGIN; INSERT INTO vectors (chunk_id, embedding_set_id, chunktext) "
             f"VALUES ('{test_id}-1', '{test_id}', {sql_text}); ROLLBACK;"],
            text=True, capture_output=True,
        )
        assert rejected.returncode != 0
        assert 'violates check constraint "vectors_chunktext_nonblank"' in rejected.stderr
        assert usable_hits([{"chunk_id": "legacy", "chunktext": blank}]) == []

    chunktext = "\t\u00a0Rom\u2003\n"
    request(vector_url, "/vectors", "POST", {**payload, "chunktext": chunktext}, 201)
    hits = request(vector_url, "/search", "POST", {"embedding_set_id": test_id, "vector": vector(1)})
    assert [row["chunktext"] for row in usable_hits(hits)] == [chunktext]


@pytest.mark.podman
def test_storage_and_search_vector_limits(vector_url, test_id):
    chunk = {"embedding_set_id": test_id, "chunk_id": f"{test_id}-1", "chunktext": "Rom"}
    query = {"embedding_set_id": test_id, "metric": "cosine"}
    for path, data in (("/vectors", chunk), ("/search", query)):
        for invalid in (vector(1e100), vector(0), vector(1e-100), [1.0] * 1023):
            problem = request(vector_url, path, "POST", {**data, "vector": invalid}, 400)
            assert problem["errors"][0]["pointer"] == "/vector"

    try:
        mixed = [1.0, 1e-100] + [0.0] * 1022
        request(vector_url, "/vectors", "POST", {**chunk, "vector": mixed}, 201)
        hits = request(vector_url, "/search", "POST", {
            **query, "metric": "euclidean", "vector": vector(0), "include_vector": True,
        })
        assert [(hit["chunk_id"], hit["distance"], hit["vector"]) for hit in hits] == [
            (chunk["chunk_id"], 1.0, vector(1.0)),
        ]
    finally:
        request(vector_url, "/chunks", "DELETE", {
            "embedding_set_id": test_id, "document_id": test_id, "from": 1,
        })


@pytest.mark.podman
def test_vector_api(vector_url, test_id):
    embedding_a = "podman-test-a-" + test_id
    embedding_b = "podman-test-b-" + test_id
    document = "podman-" + test_id
    chunk_id = f"{document}-1"
    total_before = request(vector_url, "/chunks")["chunks"]
    a = {"chunk_id": chunk_id, "embedding_set_id": embedding_a, "vector": vector(1), "chunktext": "alpha"}
    b = {"chunk_id": chunk_id, "embedding_set_id": embedding_b, "vector": vector(0.9), "chunktext": "beta"}
    for chunk in (a, b):
        assert request(vector_url, "/vectors", "POST", chunk, 201)["message"] == "Vector stored"

    assert request(vector_url, "/chunks")["chunks"] == total_before + 2
    assert request(vector_url, "/chunks?embedding_set_id=" + embedding_a)["chunks"] == 1
    assert request(vector_url, "/chunks?embedding_set_id=" + embedding_b)["chunks"] == 1
    path = f"/chunks/{chunk_id}?embedding_set_id={embedding_a}"
    stored = request(vector_url, path)
    assert stored["chunktext"] == "alpha"
    assert "vector" not in stored
    assert request(vector_url, path + "&include_vector=true")["vector"] == a["vector"]
    a["chunktext"] = "alpha-updated"
    assert request(vector_url, "/vectors", "POST", a, 201)["message"] == "Vector stored"
    assert request(vector_url, "/chunks?embedding_set_id=" + embedding_a)["chunks"] == 1
    assert request(vector_url, "/chunks/" + chunk_id + "?embedding_set_id=" + embedding_a)["chunktext"] == "alpha-updated"

    query = {"vector": vector(0.92), "num_results": 1, "metric": "euclidean"}
    filtered = request(vector_url, "/search", "POST", {**query, "embedding_set_id": embedding_a})
    assert "metadata" not in filtered[0]
    assert filtered[0]["chunktext"] == "alpha-updated"
    assert filtered[0]["embedding_set_id"] == embedding_a
    assert "embedding" not in filtered[0]
    assert "vector" not in filtered[0]
    assert len(filtered) == 1 and filtered[0]["chunk_id"] == chunk_id, filtered
    other = request(vector_url, "/search", "POST", {**query, "embedding_set_id": embedding_b})
    assert [hit["chunktext"] for hit in other] == ["beta"]
    assert request(vector_url, "/chunks/" + chunk_id + "?embedding_set_id=" + embedding_b)["chunktext"] == "beta"
    cosine = request(vector_url, "/search", "POST", {**query, "metric": "cosine", "embedding_set_id": embedding_a, "include_vector": True})
    assert len(cosine) == 1 and cosine[0]["chunk_id"] == chunk_id, cosine
    assert cosine[0]["vector"] == a["vector"]
    pattern = "/find?query=%25alpha-updated%25&embedding_set_id="
    assert request(vector_url, pattern + embedding_a) == {"chunk_ids": [chunk_id]}
    assert request(vector_url, pattern + embedding_b) == {"chunk_ids": []}
    assert request(vector_url, "/chunks/missing-" + test_id + "?embedding_set_id=" + embedding_a, expected=404)["type"] == "urn:rag:problem:not-found"

    for embedding in (embedding_a, embedding_b):
        assert request(vector_url, "/chunks", "DELETE", {
            "document_id": document, "embedding_set_id": embedding, "from": 1, "to": 1,
        })["deleted"] == 1
    assert request(vector_url, "/chunks?embedding_set_id=" + embedding_a)["chunks"] == 0
    assert request(vector_url, "/chunks?embedding_set_id=" + embedding_b)["chunks"] == 0


@pytest.mark.podman
def test_delete_chunk_range_includes_both_bounds(vector_url, test_id):
    document = f"range-{test_id}"
    for number in (8, 9, 10, 11):
        request(vector_url, "/vectors", "POST", {
            "chunk_id": f"{document}-{number}", "embedding_set_id": test_id,
            "vector": vector(1), "chunktext": str(number),
        }, expected=201)

    payload = {"document_id": document, "embedding_set_id": test_id, "from": 9, "to": 10}
    assert request(vector_url, "/chunks", "DELETE", payload) == {"deleted": 2}
    assert request(vector_url, "/chunks", "DELETE", payload) == {"deleted": 0}
    assert request(vector_url, f"/chunks/{document}-8?embedding_set_id={test_id}")["chunktext"] == "8"
    assert request(vector_url, f"/chunks/{document}-11?embedding_set_id={test_id}")["chunktext"] == "11"
    assert request(vector_url, f"/chunks?embedding_set_id={test_id}")["chunks"] == 2
    request(vector_url, "/chunks", "DELETE", {
        "document_id": document, "embedding_set_id": test_id, "from": 1,
    })


@pytest.mark.podman
def test_parallel_upserts_preserve_identity(vector_url, test_id):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    document = "parallel-" + test_id
    payload = {"chunk_id": f"{document}-1", "embedding_set_id": test_id,
               "vector": vector(1), "chunktext": "initial"}
    barrier = Barrier(6)
    def write(index):
        barrier.wait(timeout=30)
        request(vector_url, "/vectors", "POST", {**payload, "chunktext": str(index)}, 201)
    with ThreadPoolExecutor(max_workers=6) as executor:
        list(executor.map(write, range(6)))
    path = "/chunks/" + payload["chunk_id"] + "?embedding_set_id=" + test_id
    initial = request(vector_url, path)
    request(vector_url, "/vectors", "POST", payload, 201)
    assert request(vector_url, path)["id"] == initial["id"]
    assert request(vector_url, "/chunks?embedding_set_id=" + test_id)["chunks"] == 1
    request(vector_url, "/chunks", "DELETE", {
        "document_id": document, "embedding_set_id": test_id, "from": 1,
    })


@pytest.mark.podman
def test_sql_failure_rolls_back_and_reuses_connection(podman_stack):
    import subprocess
    script = """
import app
import psycopg2
from psycopg2.extensions import TRANSACTION_STATUS_IDLE
app.vector_business.ensure_db_pool()
with app.vector_business.transaction() as conn:
    with conn.cursor() as cursor:
        cursor.execute("CREATE TEMP TABLE ts06_rollback (value integer)")
try:
    with app.vector_business.transaction() as conn:
        with conn.cursor() as cursor:
            cursor.execute("INSERT INTO ts06_rollback VALUES (1)")
            cursor.execute("SELECT 1 / 0")
except psycopg2.errors.DivisionByZero:
    pass
else:
    raise AssertionError("SQL failure expected")
reused = app.vector_business.db_pool.getconn()
assert reused is conn
assert reused.get_transaction_status() == TRANSACTION_STATUS_IDLE
app.vector_business.db_pool.putconn(reused)
with app.vector_business.transaction() as conn:
    with conn.cursor() as cursor:
        cursor.execute("SELECT count(*) FROM ts06_rollback")
        assert cursor.fetchone() == (0,)
assert conn.get_transaction_status() == TRANSACTION_STATUS_IDLE
assert app.app.test_client().get("/chunks").status_code == 200
app.vector_business.db_pool.closeall()
"""
    container = "rag-test-vector-" + podman_stack["id"]
    subprocess.run(["podman", "exec", container, "python", "-c", script],
                   check=True, capture_output=True, text=True, timeout=30)


@pytest.mark.podman
def test_vector_info_while_schema_is_unavailable(podman_stack, vector_url):
    import subprocess

    def sql(statement):
        subprocess.run(["podman", "exec", f"rag-test-db-{podman_stack['id']}",
                        "psql", "-U", "admin", "-d", "vector_db", "-v", "ON_ERROR_STOP=1",
                        "-c", statement], check=True, capture_output=True, text=True, timeout=30)

    sql("ALTER TABLE vectors RENAME TO vectors_schema_check")
    try:
        info = request(vector_url, "/actuator/info")
        assert info["database"] == {"poolInitialized": True}
        assert "embeddingSetIds" not in info
        assert request(vector_url, "/actuator/health", expected=503) == {"status": "DOWN"}
    finally:
        sql("ALTER TABLE vectors_schema_check RENAME TO vectors")

    assert request(vector_url, "/actuator/health") == {"status": "UP"}
    assert "embeddingSetIds" in request(vector_url, "/actuator/info")


@pytest.mark.podman
def test_database_recovery_preserves_data_after_container_recreation(podman_stack):
    import subprocess
    import time
    import urllib.error
    import urllib.request
    import json
    suffix = podman_stack["id"]
    pod, api, db = ["rag-test-delayed-" + name + "-" + suffix for name in ("pod", "api", "db")]
    volume = f"{db}-data"
    volume_created = False
    pod_created = False

    def run(*args):
        return subprocess.run(["podman", *args], check=True, capture_output=True,
                              text=True, timeout=60).stdout.strip()
    db_image = run("inspect", podman_stack["db_container"], "--format", "{{.Image}}")
    api_image = run("inspect", "rag-test-vector-" + suffix, "--format", "{{.Image}}")
    def probe(path):
        try:
            with urllib.request.urlopen(base + path, timeout=10) as response:
                return response.status, json.load(response), response.headers.get_content_type()
        except urllib.error.HTTPError as exc:
            return exc.code, json.load(exc), exc.headers.get_content_type()
    def wait_status(path, expected):
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            try:
                result = probe(path)
                if result[0] == expected:
                    return result
            except OSError:
                pass
            time.sleep(0.5)
        raise AssertionError(f"{path} did not reach {expected}")
    def start_database():
        return run("run", "-d", "--name", db, "--pod", pod,
                   "-v", f"{volume}:/var/lib/postgresql/data", "-e", "POSTGRES_USER=admin",
                   "-e", "POSTGRES_PASSWORD=admin", "-e", "POSTGRES_DB=vector_db", db_image)

    try:
        run("volume", "create", volume)
        volume_created = True
        run("pod", "create", "--name", pod, "-p", "5500")
        pod_created = True
        run("run", "-d", "--name", api, "--pod", pod, "-e", "DB_HOST=127.0.0.1", api_image)
        infra = run("pod", "inspect", "--format", "{{.InfraContainerID}}", pod)
        port = run("port", infra, "5500/tcp").splitlines()[0].rsplit(":", 1)[1]
        base = "http://127.0.0.1:" + port
        api_id = run("inspect", api, "--format", "{{.Id}}")
        _, health, media = wait_status("/actuator/health", 503)
        assert media == "application/vnd.spring-boot.actuator.v3+json"
        assert health == {"status": "DOWN"}
        unavailable = request(base, "/actuator/info")
        assert unavailable["build"]["time"]
        assert unavailable["database"] == {"poolInitialized": False}
        assert "embeddingSetIds" not in unavailable
        wait_status("/chunks", 503)
        db_id = start_database()
        wait_status("/actuator/health", 200)
        wait_status("/chunks", 200)
        assert request(base, "/actuator/info")["embeddingSetIds"] == []
        chunk = {
            "chunk_id": "persistence-1", "embedding_set_id": f"persistence-{suffix}",
            "chunktext": "Dieser Chunk bleibt im Testvolume erhalten.",
            "vector": [1.0] + [0.0] * 1023,
        }
        chunk_path = (f"/chunks/{chunk['chunk_id']}?embedding_set_id={chunk['embedding_set_id']}"
                      "&include_vector=true")
        request(base, "/vectors", "POST", chunk, expected=201)
        stored = request(base, chunk_path)
        assert stored["chunktext"] == chunk["chunktext"]

        run("stop", db)
        run("rm", db)
        wait_status("/actuator/health", 503)
        assert "embeddingSetIds" not in request(base, "/actuator/info")
        assert start_database() != db_id
        wait_status("/actuator/health", 200)
        assert request(base, chunk_path) == stored
        hits = request(base, "/search", "POST", {
            "vector": chunk["vector"], "embedding_set_id": chunk["embedding_set_id"],
            "metric": "euclidean", "num_results": 1,
        })
        assert [hit["chunk_id"] for hit in hits] == [chunk["chunk_id"]]
        assert hits[0]["distance"] == pytest.approx(0)
        request(base, "/vectors", "POST", {**chunk, "chunk_id": "second-chunk"}, expected=201)
        other_set = "another-set"
        request(base, "/vectors", "POST", {**chunk, "embedding_set_id": other_set}, expected=201)
        info = request(base, "/actuator/info")
        assert info["database"] == {"poolInitialized": True}
        assert info["embeddingSetIds"] == [other_set, chunk["embedding_set_id"]]
        assert info["build"] == unavailable["build"]
        assert run("inspect", api, "--format", "{{.Id}}") == api_id
        assert run("inspect", api, "--format", "{{.RestartCount}}") == "0"
    finally:
        if pod_created:
            subprocess.run(["podman", "pod", "rm", "-f", pod], capture_output=True, timeout=60)
        if volume_created:
            subprocess.run(["podman", "volume", "rm", volume], capture_output=True, timeout=60)
