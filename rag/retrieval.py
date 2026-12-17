import math
import os
from rag_common.monitoring import traced_step

from rag_common.rag_results import usable_hits, validate_results
from rag_common.vector_contract import VectorInputError, parse_vector

from .embedding import compare_embeddings
from .transport import InvalidProviderResponse, provider_failure, upstream_post

VECTOR_API_URL = os.environ.get("VECTOR_API_URL", "http://host.containers.internal:5500/search")
NUM_RESULTS = 5


@traced_step("rag.retrieval", lambda hits: {"rag.retrieval.hit_count": len(hits)})
def retrieve_hits(embedding, embedding_set_id, metric, num_results, *, include_vector=False, post=upstream_post):
    """Führt eine Suche über die Vektor-API aus und liefert Treffer mit nutzbarem Text."""
    payload = {
        "vector": embedding.tolist(),
        "embedding_set_id": embedding_set_id,
        "num_results": num_results,
        "metric": metric
    }
    if include_vector:
        payload["include_vector"] = True
    response = post(VECTOR_API_URL, payload, "retrieval")
    if response.status_code != 200:
        raise provider_failure(response, "Retrieval is unavailable.")
    try:
        results = response.json()
    except ValueError as error:
        raise InvalidProviderResponse("Retrieval returned invalid JSON.") from error
    hits = []
    for row in usable_hits(validate_results(results)):
        if row.get("embedding_set_id") != embedding_set_id:
            raise InvalidProviderResponse("Retrieval returned an invalid embedding set.")
        distance = row.get("distance")
        try:
            valid_distance = type(distance) in (int, float) and math.isfinite(distance)
        except OverflowError:
            valid_distance = False
        if not valid_distance:
            raise InvalidProviderResponse("Retrieval returned an invalid distance.")
        hit = {
            "embedding_set_id": embedding_set_id,
            "chunk_id": row["chunk_id"],
            "chunktext": row["chunktext"],
            "distance": distance,
        }
        if include_vector:
            hit["vector"] = row.get("vector")
        hits.append(hit)
    return hits


def retrieval_distances(embedding, results):
    distances = []
    for row in results:
        try:
            vector = parse_vector(row.get("vector"), dimensions=len(embedding))
        except VectorInputError as error:
            raise InvalidProviderResponse("Retrieval returned an invalid stored vector.") from error
        distances.append({
            "chunk_id": row["chunk_id"],
            "distance": row["distance"],
            **compare_embeddings(embedding, vector),
        })
    return distances
