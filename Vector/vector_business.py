"""PostgreSQL operations for the Vector API."""

import os
from contextlib import contextmanager
from threading import Lock

import psycopg2
from psycopg2 import OperationalError, pool

from rag_common.api_logging import logger

DB_NAME = os.getenv("POSTGRES_DB", "vector_db")
DB_USER = os.getenv("DB_USER", "admin")
DB_PASSWORD = os.getenv("DB_PASSWORD", "admin")
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "5432"))

db_pool = None
pool_init_lock = Lock()


class DatabaseUnavailable(RuntimeError):
    """The database cannot currently serve the requested operation."""


def ensure_db_pool():
    """Retry initialization on later requests if PostgreSQL starts after the API."""
    global db_pool
    if not pool_init_lock.acquire(blocking=False):
        return
    try:
        if db_pool is not None:
            return
        try:
            db_pool = pool.ThreadedConnectionPool(
                minconn=1, maxconn=10,
                dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD,
                host=DB_HOST, port=DB_PORT, connect_timeout=3,
                options="-c statement_timeout=3000 -c lock_timeout=3000"
            )
            logger.info("DB-Connection-Pool erstellt", extra={"api_fields": {
                "event": "database_pool_initialized", "stage": "storage",
            }})
        except OperationalError as error:
            logger.warning("Database pool initialization unavailable", extra={"api_fields": {
                "event": "database_pool_unavailable", "stage": "storage",
                "problem_type": "dependency-unavailable", "error_type": type(error).__name__,
            }})
    finally:
        pool_init_lock.release()


def check_database_ready():
    with transaction() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT chunk_id, embedding_set_id, vector, chunktext FROM vectors LIMIT 0")
    return True


def database_info():
    try:
        with transaction() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT DISTINCT embedding_set_id FROM vectors ORDER BY embedding_set_id")
                embedding_set_ids = [row[0] for row in cur.fetchall()]
    except DatabaseUnavailable:
        return {"database": {"poolInitialized": db_pool is not None}}
    except psycopg2.Error as error:
        if error.pgcode not in ("42P01", "42703"):
            raise
        return {"database": {"poolInitialized": db_pool is not None}}
    return {
        "database": {"poolInitialized": db_pool is not None},
        "embeddingSetIds": embedding_set_ids,
    }


@contextmanager
def transaction():
    if db_pool is None:
        ensure_db_pool()
    current_pool = db_pool
    if current_pool is None:
        raise DatabaseUnavailable("Database pool is unavailable.")
    try:
        conn = current_pool.getconn()
    except Exception as exc:
        raise DatabaseUnavailable("Could not acquire a database connection.") from exc
    discard = False
    failed = False
    try:
        yield conn
        conn.commit()
    except BaseException as exc:
        failed = True
        try:
            conn.rollback()
        except Exception:
            discard = True
        if isinstance(exc, psycopg2.OperationalError):
            discard = True
            raise DatabaseUnavailable("Database operation is unavailable.") from exc
        raise
    finally:
        try:
            current_pool.putconn(conn, close=True) if discard or conn.closed else current_pool.putconn(conn)
        except Exception as exc:
            try:
                conn.close()
            except Exception:
                pass
            if not failed:
                raise DatabaseUnavailable("Could not return the database connection.") from exc


def count_stored_chunks(embedding_set_id):
    with transaction() as conn:
        with conn.cursor() as cur:
            if embedding_set_id:
                cur.execute("SELECT COUNT(*) FROM vectors WHERE embedding_set_id = %s", (embedding_set_id,))
            else:
                cur.execute("SELECT COUNT(*) FROM vectors")
            (count,) = cur.fetchone()
            return count


def load_chunk(chunk_id, *, embedding_set_id, include_vector):
    vector_column = ", vector::text::json AS vector" if include_vector else ""
    with transaction() as conn:
        with conn.cursor() as cur:
            cur.execute(f"""
                SELECT id, chunk_id, embedding_set_id, chunktext{vector_column}
                FROM vectors
                WHERE chunk_id = %s AND embedding_set_id = %s
            """, (chunk_id, embedding_set_id))
            row = cur.fetchone()
            if row is None:
                return None
            cols = [d[0] for d in cur.description]
            return dict(zip(cols, row))


def store_chunk(chunk_id, *, embedding_set_id, vector, chunktext):
    with transaction() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO vectors (chunk_id, embedding_set_id, vector, chunktext)
                VALUES (%s, %s, %s::VECTOR, %s)
                ON CONFLICT (chunk_id, embedding_set_id) DO UPDATE
                SET vector = EXCLUDED.vector, chunktext = EXCLUDED.chunktext
            """, (chunk_id, embedding_set_id, vector, chunktext))


def delete_chunk_range(prefix, start, end, *, embedding_set_id):
    # Compare canonical decimal numbers by length, then by digit order.
    with transaction() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                DELETE FROM vectors
                WHERE id IN (
                    SELECT id FROM (
                        SELECT id, substring(chunk_id FROM char_length(%(prefix)s) + 1) AS suffix
                        FROM vectors WHERE embedding_set_id = %(set_id)s AND starts_with(chunk_id, %(prefix)s)
                    ) AS document_chunks
                    WHERE suffix ~ '^[1-9][0-9]*$'
                      AND (length(suffix), suffix COLLATE "C") >= (length(%(start)s), %(start)s)
                      AND (%(end)s::text IS NULL OR
                           (length(suffix), suffix COLLATE "C") <= (length(%(end)s), %(end)s))
                )
            """, {"prefix": prefix, "set_id": embedding_set_id, "start": start, "end": end})
            return cur.rowcount


def search_vector_hits(query_vector, *, embedding_set_id, metric, num_results, include_vector):
    operators = {"euclidean": "<->", "cosine": "<=>"}
    distance_op = operators[metric]
    vector_column = ", vector::text::json AS vector" if include_vector else ""

    with transaction() as conn:
        with conn.cursor() as cur:
            sql = f"""
                SELECT id, chunk_id, embedding_set_id, chunktext{vector_column},
                       vector {distance_op} %s::VECTOR AS distance
                FROM vectors
                WHERE embedding_set_id = %s
                ORDER BY vector {distance_op} %s::VECTOR
                LIMIT %s
            """
            cur.execute(sql, (query_vector, embedding_set_id, query_vector, num_results))
            cols = [d[0] for d in cur.description]
            rows = [dict(zip(cols, row)) for row in cur.fetchall()]
    return rows


def find_chunk_ids(search_query, *, embedding_set_id):
    with transaction() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT chunk_id FROM vectors WHERE embedding_set_id = %s AND chunktext ILIKE %s",
                        (embedding_set_id, search_query))
            return [row[0] for row in cur.fetchall()]
