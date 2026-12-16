import math
import os
import time

from .transport import InvalidProviderResponse, ProviderUnavailable, upstream_post
from rag_common.monitoring import traced_step

RERANKER_URL = os.getenv("RERANKER_URL", "http://host.containers.internal:5000/rerank")
RERANKER_MODEL = os.getenv("RERANK_MODEL", "cross-encoder/ms-marco-MiniLM-L6-v2")


@traced_step("rag.reranking", lambda result: {"rag.reranking.selected_count": len(result[0])})
def rerank_results(query, results, model, top_k, with_scores=False, *, post=upstream_post):
    response = post(RERANKER_URL, {
        "model": model, "query": query,
        "documents": [row["chunktext"] for row in results]}, "reranking")
    if response.status_code == 502:
        raise InvalidProviderResponse("Reranker rejected an invalid upstream response.")
    if response.status_code != 200:
        raise ProviderUnavailable("Reranking is unavailable.")
    try:
        body = response.json()
        reported_model = body["model"]
        if reported_model != model.strip():
            raise InvalidProviderResponse("Reranking returned an unexpected model.")
        ranked = body["ranked_documents"]
        if not isinstance(ranked, list):
            raise ValueError()
        seen = set()
        for row in ranked:
            index = row["original_index"]
            if type(index) is not int or not 0 <= index < len(results) or index in seen:
                raise ValueError()
            seen.add(index)
            score = row["score"]
            if type(score) not in (int, float) or not math.isfinite(score):
                raise InvalidProviderResponse("Reranking returned an invalid score.")
        selected = []
        for row in ranked[:top_k]:
            result = dict(results[row["original_index"]])
            if with_scores:
                result.update(rerank_score=row["score"], original_index=row["original_index"])
            selected.append(result)
        return selected, reported_model
    except InvalidProviderResponse:
        raise
    except (ValueError, TypeError, KeyError, OverflowError) as exc:
        raise InvalidProviderResponse("Reranking returned an invalid document mapping.") from exc


def select_hits(query, results, model, top_k, *, with_scores, post=upstream_post):
    if not results or top_k == 0:
        return results, None
    started = time.monotonic()
    selected, reported_model = rerank_results(query, results, model, top_k, with_scores=with_scores, post=post)
    return selected, {"model": reported_model, "duration": time.monotonic() - started}
