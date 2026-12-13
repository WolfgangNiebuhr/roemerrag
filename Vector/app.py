import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rag_common.chunk_text import has_chunk_text
from rag_common.api_logging import configure_api_logging
from rag_common.http_errors import (
    Problem, boolean_field, install, invalid_request, json_object, problem_response, text_field, validating_request,
)
from rag_common.vector_contract import VECTOR_DIMENSIONS, VectorInputError, parse_search_options, parse_vector
from rag_common.health import install_actuator
from rag_common.monitoring import install_monitoring
from flask import Flask, request, jsonify

if __package__:
    from . import vector_business
else:
    import vector_business

app = Flask(__name__)
install(app, default_stage="storage")
install_monitoring(app, "vector-api")


@app.errorhandler(vector_business.DatabaseUnavailable)
def database_unavailable(error):
    return problem_response("dependency-unavailable", "Database is unavailable.")


install_actuator(app, check=vector_business.check_database_ready, info=vector_business.database_info)


def resolve_set_id(data, *, required=False, query_parameter=False):
    return text_field(
        data, "embedding_set_id",
        required=required, query_parameter=query_parameter,
    )


def validated_vector(raw_vector, *, require_nonzero):
    try:
        return parse_vector(raw_vector, dimensions=VECTOR_DIMENSIONS, require_nonzero=require_nonzero)
    except VectorInputError as error:
        invalid_request(str(error), error.field)


def parse_delete_range(data):
    document_id = text_field(data, "document_id")
    start = data.get("from")
    if type(start) is not int or start < 1:
        invalid_request("from muss eine positive ganze Zahl sein.", "from")
    end = data.get("to")
    if "to" in data and (type(end) is not int or end < start):
        invalid_request("to muss eine ganze Zahl größer oder gleich from sein.", "to")
    if "chunk_id" in data:
        invalid_request("Für Löschungen document_id und from verwenden.", "chunk_id")
    return document_id + "-", str(start), str(end) if end is not None else None


@app.route("/chunks", methods=["GET"])
def count_chunks():
    """Optionaler Filter: ?embedding_set_id=...  -> zählt Zeilen"""
    with validating_request():
        embedding_set_id = resolve_set_id(request.args, query_parameter=True)
    count = vector_business.count_stored_chunks(embedding_set_id)
    return jsonify({"chunks": count})


@app.route("/chunks/<chunk_id>", methods=["GET"])
def get_chunk(chunk_id):
    """Liest einen Chunk. include_vector=true liefert zusätzlich den gespeicherten Vektor."""
    with validating_request():
        embedding_set_id = resolve_set_id(request.args, required=True, query_parameter=True)
        include_vector = boolean_field(request.args, "include_vector", query_parameter=True)
    chunk = vector_business.load_chunk(chunk_id, embedding_set_id=embedding_set_id, include_vector=include_vector)
    if chunk is None:
        raise Problem("not-found", "Der angefragte Chunk wurde nicht gefunden.")
    return jsonify(chunk)


@app.route("/vectors", methods=["POST"])
def upsert_chunk():
    """
    Body (JSON): {chunk_id, embedding_set_id, vector, chunktext}
    - vector: JSON-Zahlenliste im Speicherformat mit positiver Norm
    """
    with validating_request():
        data = json_object()
        embedding_set_id = resolve_set_id(data, required=True)
        chunk_id = text_field(data, "chunk_id")
        chunktext = data.get("chunktext")
        if not has_chunk_text(chunktext):
            invalid_request("chunktext muss ein nichtleerer String sein.", "chunktext")
        vector = validated_vector(data.get("vector"), require_nonzero=True)

    vector_business.store_chunk(chunk_id, embedding_set_id=embedding_set_id, vector=vector, chunktext=chunktext)
    return jsonify({"message": "Vector stored"}), 201


@app.delete("/chunks")
def delete_chunks():
    with validating_request():
        data = json_object()
        set_id = resolve_set_id(data, required=True)
        prefix, start, end = parse_delete_range(data)

    deleted = vector_business.delete_chunk_range(prefix, start, end, embedding_set_id=set_id)
    return jsonify({"deleted": deleted})


@app.route("/search", methods=["POST"])
def search_vectors():
    """
    Body (JSON): {vector, num_results?, metric?, embedding_set_id, include_vector?}
    - vector: JSON-Zahlenliste im Speicherformat, bei Cosinus mit positiver Norm
    """
    with validating_request():
        data = json_object()
        embedding_filter = resolve_set_id(data, required=True)
        include_vector = boolean_field(data, "include_vector")
        try:
            metric, num_results = parse_search_options(data, default_count=10)
        except VectorInputError as error:
            invalid_request(str(error), error.field)
        query_vector = validated_vector(data.get("vector"), require_nonzero=metric == "cosine")

    hits = vector_business.search_vector_hits(
        query_vector, embedding_set_id=embedding_filter, metric=metric,
        num_results=num_results, include_vector=include_vector,
    )
    fields = ("id", "chunk_id", "embedding_set_id", "chunktext", "distance")
    if include_vector:
        fields += ("vector",)
    return jsonify([{field: hit[field] for field in fields} for hit in hits])


@app.route("/find", methods=["GET"])
def find_chunks():
    """Find chunk IDs whose chunktext matches the ILIKE pattern in query."""
    with validating_request():
        search_query = text_field(request.args, "query", query_parameter=True)
        embedding_set_id = resolve_set_id(request.args, required=True, query_parameter=True)
    chunk_ids = vector_business.find_chunk_ids(search_query, embedding_set_id=embedding_set_id)
    return jsonify({"chunk_ids": chunk_ids})


if __name__ == "__main__":
    configure_api_logging("vector-api")
    app.run(host="0.0.0.0", port=5500)
