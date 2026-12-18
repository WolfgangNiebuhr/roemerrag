import sys
from rag_common.rag_results import validate_results
from rag_common.cli_http import ApiRequestError, REQUEST_TIMEOUT, get_json, post_json, rag_api_base_url
import argparse
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import quote
from rag.embedding_config import EMBEDDING_SET_ID

VECTOR_API_BASE_URL = os.getenv("VECTOR_API_BASE_URL", "http://127.0.0.1:5500").rstrip("/")


def export_results(query, results, filename="search_results.json"):
    """Exportiert Query und Suchergebnisse in eine JSON-Datei."""
    temporary = None
    try:
        destination = Path(filename)
        export_data = {
            "query": query,
            "passages": [(result["chunk_id"], result["chunktext"]) for result in results]
        }

        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=destination.parent,
                                delete=False) as file:
            temporary = Path(file.name)
            json.dump(export_data, file, ensure_ascii=False, indent=2)
        temporary.replace(destination)

        print(f"Ergebnisse erfolgreich nach '{filename}' exportiert.")

    except Exception as e:
        raise RuntimeError("Export fehlgeschlagen: " + str(e)) from e
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

class GermanArgumentParser(argparse.ArgumentParser):
    """Keep argparse diagnostics local to this CLI, without global translations."""
    def error(self, message):
        translations = (
            ("the following arguments are required: ", "Folgende Pflichtparameter fehlen: "),
            ("one of the arguments ", "Pflichtparameter fehlen. Verwende genau einen dieser Parameter: "),
            (" is required", ""),
            ("unrecognized arguments: ", "Unbekannte Argumente: "),
            ("expected one argument", "ein Wert muss angegeben werden"),
            ("ignored explicit argument", "diese Option akzeptiert keinen Wert"),
            ("not allowed with argument ", "nicht kombinierbar mit Parameter "),
            ("argument ", "Parameter "),
        )
        for original, translated in translations:
            message = message.replace(original, translated)
        self.print_usage(sys.stderr)
        self.exit(2, f"{self.prog}: Fehler: {message}\n")

    def format_usage(self):
        return super().format_usage().replace("usage: ", "Aufruf: ", 1)


def german_integer(value):
    try:
        return int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"{value!r} ist keine ganze Zahl.") from error


def metric_value(value):
    if value not in ("cosine", "euclidean"):
        raise argparse.ArgumentTypeError(f"{value!r} ist ungültig; erlaubt sind cosine und euclidean (L2-Distanz).")
    return value


def seconds(value):
    """API durations already use seconds; preserve missing measurements."""
    return "nicht verfuegbar" if value is None else f"{value:.2f} s"


def print_matching_chunks(search_text, embedding_set_id):
    set_params = {"embedding_set_id": embedding_set_id}
    literal = search_text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    matches = get_json(f"{VECTOR_API_BASE_URL}/find", {
        **set_params, "query": f"%{literal}%",
    }, "Vector-API", REQUEST_TIMEOUT)
    chunk_ids = matches.get("chunk_ids") if isinstance(matches, dict) else None
    if not isinstance(chunk_ids, list) or any(not isinstance(chunk_id, str) or not chunk_id for chunk_id in chunk_ids):
        raise RuntimeError("Vector-API: Ungültige Trefferliste.")
    if not chunk_ids:
        print("Keine Treffer.")
    for chunk_id in chunk_ids[:10]:
        chunk = get_json(f"{VECTOR_API_BASE_URL}/chunks/{quote(chunk_id, safe='')}",
                         set_params, "Vector-API", REQUEST_TIMEOUT)
        if not isinstance(chunk, dict) or chunk.get("chunk_id") != chunk_id or not isinstance(chunk.get("chunktext"), str):
            raise RuntimeError("Vector-API: Ungültige Chunk-Antwort.")
        print(chunk_id)
        print(chunk["chunktext"])
        print()


def main():
    parser = GermanArgumentParser(allow_abbrev=False, description="Interaktives KI-Tool für Embedding, Suche und Antwortgenerierung.")
    parser.add_argument("--metric", type=metric_value, metavar="{cosine,euclidean}", default="cosine", help="Die zu verwendende Metrik (z.B. 'euclidean', 'cosine').")
    parser.add_argument("--embedding-set-id", help="Die Kennung der zu verwendenden Embeddings.")
    parser.add_argument("--num_results", type=german_integer, default=5, help="Anzahl der zu suchenden Vektoren.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--query", type=str, help="Die Query, die verarbeitet werden soll.")
    mode.add_argument("--find", metavar="SUCHTEXT", help="Bis zu zehn Chunks mit diesem Text suchen.")
    parser.add_argument("--top_k", type=german_integer, default=6, help="Anzahl der Top-Rerank-Ergebnisse.")
    parser.add_argument("--reranker", help="Zu verwendendes Reranker-Modell")
    parser.add_argument("--answer-model", help="Antwortmodell")

    args = parser.parse_args()

    if not 1 <= args.num_results <= 100:
        parser.error(f"--num_results: {args.num_results!r} ist ungültig; erlaubt sind ganze Zahlen von 1 bis 100.")
    if args.top_k < 0:
        parser.error(f"--top_k: {args.top_k!r} ist ungültig; erwartet wird eine ganze Zahl >= 0 (0 deaktiviert Reranking).")
    search_field = "find" if args.find is not None else "query"
    optional_fields = {
        "answer_model": args.answer_model,
        "embedding_set_id": args.embedding_set_id,
        "reranker": args.reranker,
    }
    for field, value in {search_field: getattr(args, search_field), **optional_fields}.items():
        if value is not None and not value.strip():
            option = f"--{field.replace('_', '-')}"
            parser.error(f"{option}: erwartet wird ein nichtleerer Text.")

    try:
        if args.find is not None:
            print_matching_chunks(args.find, args.embedding_set_id or EMBEDDING_SET_ID)
            return 0
        payload = {
            "query": args.query,
            "metric": args.metric,
            "num_results": args.num_results,
            "top_k": args.top_k,
        }
        payload.update({field: value for field, value in optional_fields.items() if value is not None})
        body = post_json(f"{rag_api_base_url()}/process", payload, "RAG", REQUEST_TIMEOUT)
        if not isinstance(body, dict) or body.get("status") not in ("ok", "no_context") or not isinstance(body.get("response"), str):
            raise RuntimeError("RAG: Ungueltige Antwort.")
        retrieved = validate_results(body.get("retrieved_results"))
        selected = validate_results(body.get("selected_results"))
        print("Frage:", args.query)
        timings = body.get("timings") or {}
        print("\nRetrieval")
        print("Embedding-Laufzeit:", seconds(timings.get("embedding_duration")))
        print("Retrieval inklusive Frage-Embedding:", seconds(timings.get("retrieval_duration")))
        print("Gefundene Chunks:")
        for index, row in enumerate(retrieved, 1):
            print(f"{index}. {row['chunk_id']}")
        if body["status"] == "ok":
            print()
            export_results(args.query, retrieved)

        print("\nReranking")
        reranking = body.get("reranking")
        if reranking:
            print("Modell:", reranking["model"])
            print("Laufzeit:", seconds(timings.get("reranking_duration")))
            print("Ausgewaehlte Chunks:")
            for index, row in enumerate(selected, 1):
                print(f"{index}. {row['chunk_id']}")
        else:
            print("Deaktiviert." if args.top_k == 0 else "Nicht ausgefuehrt (kein Kontext).")

        print("\nAntwortgenerierung")
        if body["status"] == "ok":
            print("Modell:", body.get("answer_model") or "nicht verfügbar")
        print("\nAntwort:")
        print(body["response"])
        print("\nRAG-Pipeline-Gesamtdauer:", seconds(timings.get("pipeline_duration")))
        print("Generierungsverarbeitung im RAG-Dienst:", seconds(timings.get("generation_duration")))
        if body["status"] == "no_context":
            print("\nKeine Generierung (no_context).")
            return 0
        metrics = body.get("metrics") or {}
        print("\nToken:")
        for key, label in (("prompt_tokens", "Prompt"), ("answer_tokens", "Antwort")):
            value = metrics.get(key)
            print(f"{label}: {value if value is not None else 'nicht verfuegbar'}")
        rate = metrics.get("answer_rate")
        print("Antwort-Rate:", f"{rate:.2f} Token/s" if rate is not None else "nicht verfuegbar")
        return 0
    except ApiRequestError as exc:
        step = {
            "embedding": "Aufbereitung der Frage",
            "retrieval": "Quellensuche",
            "reranking": "Sortierung der Suchtreffer",
            "generation": "Antworterstellung",
        }.get(exc.stage)
        prefix = f"{step} fehlgeschlagen. " if step else ""
        print(f"Fehler: {prefix}{exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Fehler: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
