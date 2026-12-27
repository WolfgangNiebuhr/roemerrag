import hashlib
import json
from statistics import mean
from string import Formatter
from time import monotonic

from rag_common.rag_results import source_context, usable_hits
from rag_common.vector_contract import parse_search_options

from .gold import fields, nonempty, require


def validate_config(config, artifact):
    fields(config, "name embedding_set_id embedding_model metric num_results top_k reranking generation", "config")
    for key in ("name", "embedding_model"):
        require(nonempty(config[key]), key)
    require(config["embedding_set_id"] == artifact["embedding_set_id"], "embedding_set_id")
    parse_search_options(config, default_count=20)
    for key in ("num_results", "top_k"):
        require(type(config[key]) is int and config[key] > 0, key)
    reranking = config["reranking"]
    require(isinstance(reranking, dict) and reranking.keys() <= {"enabled", "model"}
            and type(reranking.get("enabled")) is bool, "reranking")
    if reranking["enabled"] or "model" in reranking:
        require(nonempty(reranking.get("model")), "reranking.model")
    generation = config["generation"]
    fields(generation, "model system_prompt user_prompt", "generation")
    for key, value in generation.items():
        require(nonempty(value), "generation." + key)
    placeholders = [field for _, field, _, _ in Formatter().parse(generation["user_prompt"]) if field is not None]
    require("context" in placeholders and set(placeholders) <= {"context", "question"}, "generation.user_prompt")
    generation["user_prompt"].format(context="", question="")
    return config


def retrieval_scores(ranked, gold):
    matches = [rank for rank, hit in enumerate(ranked, 1) if hit["chunk_id"] in gold]
    found = {hit["chunk_id"] for hit in ranked if hit["chunk_id"] in gold}
    return (1 / matches[0] if matches else 0, len(found) / len(gold))


def evaluate(config, artifact, get, post, judge, extra_metrics=()):
    validate_config(config, artifact)
    expected_embedding = config["embedding_model"]
    require(get("/actuator/info")["configuredModels"]["embedding"] == expected_embedding, "embedding_model")
    k = config["top_k"]
    reranking = config["reranking"]
    generation = config["generation"]
    params = {
        "experiment_config_name": config["name"],
        "embedding_set_id": config["embedding_set_id"],
        "document_version": artifact["document_version"],
        "reference_dataset_id": hashlib.sha256("\n".join(sorted(
            ref["sha256"] for ref in artifact["references"])).encode()).hexdigest(),
        "embedding_model": expected_embedding,
        "metric": config["metric"], "num_results": config["num_results"], "top_k": k,
        "reranking_enabled": reranking["enabled"], "reranker_model": "nicht angewendet",
        "answer_model": "nicht angewendet",
    }
    durations = {step: [] for step in ("retrieval", "reranking", "generation", "total")}
    reciprocal, recalls, answers = [], [], []
    no_context = 0
    unscorable = []
    questions = artifact["questions"]
    for q in questions:
        step = "Retrieve"
        query = {"query": q["frage"]}
        try:
            started = monotonic()
            retrieved = post("/evaluate/retrieve", dict(
                query, embedding_set_id=config["embedding_set_id"],
                metric=config["metric"], num_results=config["num_results"],
            ))
            require(retrieved["embedding_model"] == expected_embedding, "embedding_model")
            ranked = retrieved["results"]
            durations["retrieval"].append(retrieved["timings"]["retrieval_duration"])
            if ranked and reranking["enabled"]:
                step = "Rerank"
                reranked = post("/evaluate/rerank", dict(query, results=ranked, top_k=k, reranker=reranking["model"]))
                ranked = reranked["results"]
                params["reranker_model"] = reranked["reranker"]
                durations["reranking"].append(reranked["timings"]["reranking_duration"])
            ranked = ranked[:k]
            step = "Generate"
            generated = post("/evaluate/generate", dict(
                query, results=ranked, answer_model=generation["model"],
                system_prompt=generation["system_prompt"], user_prompt=generation["user_prompt"],
            ))
            durations["total"].append(monotonic() - started)
            durations["generation"].append(generated["timings"]["generation_duration"])
            selected = usable_hits(ranked)
            require(generated["chunks"] == [hit["chunk_id"] for hit in selected], "chunks")
            require(generated["status"] == ("ok" if selected else "no_context"), "status")
            if selected:
                params["answer_model"] = generated["answer_model"]
                step = "G-Eval"
                answers.append(judge(q, generated["response"], source_context(selected)))
            else:
                no_context += 1
                answers.append(0)
            if q["gold_chunk_ids"]:
                rr, recall = retrieval_scores(ranked, set(q["gold_chunk_ids"]))
                reciprocal.append(rr)
                recalls.append(recall)
            else:
                unscorable.append(f"{q['question_id']} {q['frage']}: nicht bewertbar für MRR und Recall@{k}")
        except Exception as exc:
            raise RuntimeError(f"{q['question_id']} {q['frage']} · {step}: {exc}") from exc
    for message in unscorable:
        print(message)
    evidence = [item for q in questions for item in q["belege"]]
    params.update(question_count=len(questions), retrieval_evaluable_count=len(recalls),
                  covered_evidence_count=sum(bool(item["chunk_ids"]) for item in evidence),
                  evidence_count=len(evidence))
    metrics = {
        "mrr": mean(reciprocal) if reciprocal else None,
        f"recall_at_{k}": mean(recalls) if recalls else None,
        "answer_correctness": mean(answers),
        "no_context_count": no_context,
    }
    metrics.update({f"avg_{step}_duration_seconds": mean(times) for step, times in durations.items() if times})
    for calculate in extra_metrics:
        key, value = calculate(artifact, config)
        require(key not in metrics, key)
        metrics[key] = value
    return params, metrics
