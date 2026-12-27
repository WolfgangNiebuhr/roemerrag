from string import Formatter
from rag_common.monitoring import traced_step

from rag_common.rag_results import generation_metrics, source_context, usable_hits

from .embedding_config import ANSWER_MODEL as ANSWER_MODEL_NAME
from .ollama_endpoint import resolve_ollama_base_url
from .transport import InvalidProviderResponse, provider_failure, upstream_post


@traced_step("rag.generation")
def generate_answer(context, question, model=None, system_prompt=None, user_prompt=None, *, post=upstream_post, strict_context=False):
    system_prompt = system_prompt or (
        "Beantworte Fragen zur römischen Geschichte ausschließlich anhand des bereitgestellten Kontexts. "
        "Beantworte jeden belegbaren Teil der Frage. Benenne bei teilweise beantwortbaren Fragen "
        "ausdrücklich, welche Angaben im Kontext fehlen. Wenn kein Teil beantwortbar ist, sage, "
        "dass sich die Frage aus dem Kontext nicht beantworten lässt. Ergänze weder Vermutungen "
        "noch eigenes Hintergrundwissen.\n\n"
        "Wenn sich die Quellen zum selben Sachverhalt widersprechen und der Kontext den Widerspruch "
        "nicht auflöst, nenne beide Angaben als widersprüchlich. Schließe diesen Teil der Antwort "
        "mit dem Satz ab: „Aus den verfügbaren Quellen lässt sich nicht entscheiden, welche Angabe zutrifft.“\n"
        "Beispiel für diesen Fall: „Der Heerführer ist belegt. Zur Truppenstärke widersprechen sich "
        "die Quellen: Eine nennt 5.000, die andere 7.000 Soldaten. Aus den verfügbaren Quellen lässt "
        "sich nicht entscheiden, welche Angabe zutrifft.“ Übernimm Angaben aus dem Beispiel nur, "
        "wenn sie auch im Kontext stehen."
    )
    payload = {
        "model": model or ANSWER_MODEL_NAME,
        "stream": False,
        "system": system_prompt,
        "prompt": (user_prompt or "Kontext:\n{context}\n\nFrage: {question}").format(context=context, question=question)
    }
    if strict_context:
        payload.update(truncate=False, shift=False)
    response = post(resolve_ollama_base_url() + "/api/generate", payload, "generation")
    if response.status_code != 200:
        raise provider_failure(response, "Generation is unavailable.", ollama=True)

    try:
        data = response.json()
    except ValueError as exc:
        raise InvalidProviderResponse("Generation returned invalid JSON.") from exc
    if not isinstance(data, dict) or not isinstance(data.get("response"), str):
        raise InvalidProviderResponse("Generation returned an invalid answer.")
    if strict_context and data.get("done_reason") == "length":
        raise InvalidProviderResponse("Generation reached the Ollama output limit.")
    reported_model = data.get("model")
    requested_model = payload["model"]
    # A missing tag on the final path segment selects Ollama's latest tag.
    def tagged(name):
        return name if ":" in name.rsplit("/", 1)[-1] else name + ":latest"

    if (not isinstance(reported_model, str) or not reported_model.strip()
            or tagged(reported_model) != tagged(requested_model)):
        raise InvalidProviderResponse("Generation returned an unexpected model.")
    answer = data["response"]
    metrics = generation_metrics(data)
    return answer, metrics, reported_model


def generate_from_hits(query, results, model, *, post=upstream_post, **prompts):
    selected = usable_hits(results)
    context = source_context(selected)
    if selected:
        answer, metrics, reported_model = generate_answer(context, query, model, post=post, **prompts)
    else:
        answer = "Die Frage kann basierend auf dem gegebenen Kontext nicht beantwortet werden."
        metrics = None
        reported_model = None
    return {
        "results": selected, "context": context, "status": "ok" if selected else "no_context",
        "response": answer, "metrics": metrics, "answer_model": reported_model, "chunks": [row["chunk_id"] for row in selected],
    }


def valid_user_prompt(template):
    try:
        return all(
            field is None or (field in ("context", "question") and not spec and not conversion)
            for _, field, spec, conversion in Formatter().parse(template)
        )
    except ValueError:
        return False
