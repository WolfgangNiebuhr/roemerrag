import time

if not __package__:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from flask import Flask, g, jsonify, request

from rag import embedding, generation, reranking, retrieval, transport
from rag.embedding_config import EMBEDDING_SET_ID
from rag.ollama_endpoint import OllamaResolutionError
from rag_common.api_logging import configure_api_logging
from rag_common.health import install_actuator
from rag_common.http_errors import (
    boolean_field, install, invalid_request, json_object, problem_response, text_field, validating_request,
)
from rag_common.rag_results import STRICT_CONTEXT_HEADER, InvalidResults, validate_results
from rag_common.monitoring import install_monitoring
from rag_common.vector_contract import VECTOR_DIMENSIONS, VectorInputError, parse_search_options, parse_vector

app = Flask(__name__)
install(app, default_stage="processing")
install_monitoring(app, "rag-api")

install_actuator(app, info=lambda: {"configuredModels": {
    "embedding": embedding.EMBEDDING_MODEL_NAME,
    "answer": generation.ANSWER_MODEL_NAME,
    "reranker": reranking.RERANKER_MODEL,
}})


@app.errorhandler(transport.ProviderUnavailable)
def provider_unavailable(error):
    return problem_response(error.kind, str(error), log_fields=getattr(error, "log_fields", None),
                            retryable=isinstance(error, transport.ProviderTimeout) and g.stage != "generation")


@app.errorhandler(OllamaResolutionError)
def ollama_resolution_failed(error):
    return problem_response(
        "dependency-unavailable", "Ollama ist nicht erreichbar.",
        log_fields={"event": "ollama_discovery_failed", "target": "ollama", "probes": error.probes},
    )


@app.errorhandler(InvalidResults)
@app.errorhandler(transport.InvalidProviderResponse)
def invalid_upstream_response(error):
    return problem_response("upstream-invalid-response", str(error),
                            log_fields=getattr(error, "log_fields", None))


def upstream_post(url, payload, stage):
    return transport.upstream_post(url, payload, stage, request_id=g.request_id)


def read_rag_request():
    data = json_object()
    text_field(data, "query")
    return data


def parse_retrieval_options(data):
    embedding_set = text_field(data, "embedding_set_id", required=False) or EMBEDDING_SET_ID
    try:
        metric, count = parse_search_options(data, default_count=retrieval.NUM_RESULTS)
    except VectorInputError as error:
        invalid_request(str(error), error.field)
    return embedding_set, metric, count


def parse_reranking_options(data, *, default_top_k):
    text_field(data, "reranker", required=False)
    top_k = data.get("top_k", default_top_k)
    if type(top_k) is not int or top_k < 0:
        invalid_request("top_k muss eine ganze Zahl >= 0 sein.", "top_k")
    return data.get("reranker", reranking.RERANKER_MODEL), top_k


def validate_evaluation_results(data):
    try:
        validate_results(data.get("results"))
    except InvalidResults:
        invalid_request("results muss Chunkobjekte mit chunk_id und chunktext enthalten.", "results")


def parse_generation_options(data, *, allow_custom_prompts=True):
    text_field(data, "answer_model", required=False)
    model = data.get("answer_model", generation.ANSWER_MODEL_NAME)
    if not allow_custom_prompts:
        return model, {}

    text_field(data, "system_prompt", required=False)
    template = text_field(data, "user_prompt", required=False)
    if template is not None and not generation.valid_user_prompt(template):
        invalid_request("user_prompt erlaubt nur {context} und {question}.", "user_prompt")
    prompts = {key: data[key] for key in ("system_prompt", "user_prompt") if key in data}
    return model, prompts


def process_hit_fields(results):
    return [{"chunk_id": row["chunk_id"], "chunktext": row["chunktext"]} for row in results]


def token_metrics(metrics):
    if metrics is None:
        return None
    return {name: value for name, value in metrics.items() if not name.endswith("_duration")}


def run_retrieval(query, embedding_set, metric, count, *, supplied_vector=None, include_vector=False, with_metrics=False):
    started = time.monotonic()
    g.stage = "embedding"
    query_vector, embedding_metrics = embedding.embed_query(
        query, supplied_vector=supplied_vector, with_metrics=with_metrics, post=upstream_post,
    )
    embedding_duration = time.monotonic() - started if supplied_vector is None else None
    g.stage = "retrieval"
    results = retrieval.retrieve_hits(
        query_vector, embedding_set, metric, count, include_vector=include_vector, post=upstream_post,
    )
    return results, query_vector, embedding_metrics, {
        "embedding_duration": embedding_duration,
        "retrieval_duration": time.monotonic() - started,
    }


def run_generation(query, results, model, **prompts):
    g.stage = "generation"
    started = time.monotonic()
    generated = generation.generate_from_hits(query, results, model, post=upstream_post, **prompts)
    return generated, time.monotonic() - started


@app.post("/evaluate/retrieve")
def evaluate_retrieve():
    with validating_request():
        data = read_rag_request()
        include_distances = boolean_field(data, "include_distances")
        include_query_vector = boolean_field(data, "include_query_vector")
        reference_text = text_field(data, "reference_text", required=False)
        supplied_vector = None
        if "vector" in data:
            if reference_text is not None:
                invalid_request("reference_text erfordert ein vom Dienst erzeugtes Frageembedding.", "reference_text")
            try:
                supplied_vector = parse_vector(
                    data["vector"], dimensions=VECTOR_DIMENSIONS, require_nonzero=data.get("metric") == "cosine",
                )
            except VectorInputError as error:
                invalid_request(str(error), error.field)
        embedding_set, metric, count = parse_retrieval_options(data)
    g.trial_variant = {
        "embedding_set_id": embedding_set, "metric": metric, "num_results": count,
        "embedding_model": embedding.EMBEDDING_MODEL_NAME if supplied_vector is None else None,
        "include_distances": include_distances, "include_query_vector": include_query_vector,
        "compare_reference": reference_text is not None,
    }
    results, query_vector, embedding_metrics, timings = run_retrieval(
        data["query"], embedding_set, metric, count, supplied_vector=supplied_vector,
        include_vector=include_distances, with_metrics=True,
    )
    diagnostics = {}
    if include_distances:
        diagnostics["hits"] = retrieval.retrieval_distances(query_vector, results)
        results = [{key: value for key, value in row.items() if key != "vector"} for row in results]
    if reference_text is not None:
        g.stage = "embedding"
        reference_vector, _ = embedding.embed_query(reference_text, post=upstream_post)
        diagnostics["reference"] = embedding.compare_embeddings(query_vector, reference_vector)
    g.trial_outcome = "ok" if results else "no_context"
    return jsonify(results=results,
                   embedding_model=embedding.EMBEDDING_MODEL_NAME if supplied_vector is None else None,
                   embedding_set_id=embedding_set, metric=metric,
                   metrics={"retrieved_count": len(results), "embedding": token_metrics(embedding_metrics)},
                   timings=timings,
                   **({"vector": query_vector.tolist()} if include_query_vector else {}),
                   **({"diagnostics": diagnostics} if diagnostics else {}))


@app.post("/evaluate/rerank")
def evaluate_rerank():
    with validating_request():
        data = read_rag_request()
        validate_evaluation_results(data)
        model, top_k = parse_reranking_options(data, default_top_k=5)
    g.trial_variant = {"reranker": model, "top_k": top_k}
    g.stage = "reranking"
    selected, reranking_info, duration = reranking.select_hits(
        data["query"], data["results"], model, top_k, with_scores=True, post=upstream_post,
    )
    g.trial_outcome = "ok" if selected else "no_context"
    return jsonify(results=selected, reranker=reranking_info["model"] if reranking_info else model,
                   status=g.trial_outcome,
                   metrics={"input_count": len(data["results"]), "selected_count": len(selected)},
                   timings={"reranking_duration": duration})


@app.post("/evaluate/generate")
def evaluate_generate():
    with validating_request():
        data = read_rag_request()
        validate_evaluation_results(data)
        answer_model, prompts = parse_generation_options(data)
    g.trial_variant = {
        "answer_model": answer_model,
        "custom_system_prompt": "system_prompt" in prompts,
        "custom_user_prompt": "user_prompt" in prompts,
    }
    if request.headers.get(STRICT_CONTEXT_HEADER) == "true":
        prompts["strict_context"] = True
    generated, duration = run_generation(data["query"], data["results"], answer_model, **prompts)
    g.trial_outcome = generated["status"]
    return jsonify(response=generated["response"], chunks=generated["chunks"],
                   status=generated["status"], metrics=token_metrics(generated["metrics"]),
                   answer_model=generated["answer_model"] or answer_model,
                   timings={"generation_duration": duration})


@app.route('/process', methods=['POST'])
def process_request():
    with validating_request():
        data = read_rag_request()
        embedding_set, metric, count = parse_retrieval_options(data)
        model, top_k = parse_reranking_options(data, default_top_k=0)
        answer_model, _ = parse_generation_options(data, allow_custom_prompts=False)
    g.trial_variant = {
        "embedding_set_id": embedding_set, "metric": metric, "num_results": count,
        "embedding_model": embedding.EMBEDDING_MODEL_NAME,
        "reranker": model, "top_k": top_k, "answer_model": answer_model,
    }
    pipeline_started = time.monotonic()
    query = data["query"]
    retrieved, _, _, timings = run_retrieval(query, embedding_set, metric, count)
    g.stage = "reranking"
    selected, reranking_info, timings["reranking_duration"] = reranking.select_hits(
        query, retrieved, model, top_k, with_scores=False, post=upstream_post,
    )
    generated, timings["generation_duration"] = run_generation(query, selected, answer_model)
    timings["pipeline_duration"] = time.monotonic() - pipeline_started
    g.trial_outcome = generated["status"]
    return jsonify(retrieved_results=process_hit_fields(retrieved),
                   selected_results=process_hit_fields(generated["results"]),
                   reranking=reranking_info, timings=timings, chunks=generated["chunks"],
                   status=generated["status"], response=generated["response"], metrics=token_metrics(generated["metrics"]),
                   answer_model=generated["answer_model"])


if __name__ == '__main__':
    configure_api_logging("rag-api")
    app.run(host='0.0.0.0', port=5600)
