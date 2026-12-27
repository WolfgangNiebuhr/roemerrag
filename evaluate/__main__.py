import argparse
import json
import os
import sys
from pathlib import Path
from time import time_ns

import requests

from rag_common.rag_results import STRICT_CONTEXT_HEADER

from .gold import prepare, validate
from .run import evaluate, validate_config
from .tracking import publish


def endpoint(env, port):
    return os.environ.get(env, f"http://127.0.0.1:{port}").rstrip("/")


def get(base, path, **params):
    response = requests.get(base + path, params=params, timeout=60)
    response.raise_for_status()
    return response.json()


def post(base, path, payload):
    headers = {STRICT_CONTEXT_HEADER: "true"} if path == "/evaluate/generate" else {}
    response = requests.post(base + path, json=payload, headers=headers, timeout=300)
    response.raise_for_status()
    return response.json()


def load(path, validate_value):
    try:
        return validate_value(json.loads(path.read_bytes()))
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}") from exc


def run(args):
    start_time = time_ns() // 1_000_000
    artifact = load(args.gold, validate)
    config = load(args.config, lambda value: validate_config(value, artifact))
    from .judge import AnswerJudge, STEPS

    judge = AnswerJudge(endpoint("OLLAMA_BASE_URL", 11434))
    rag = endpoint("RAG_API_BASE_URL", 5600)
    params, metrics = evaluate(config, artifact, lambda path: get(rag, path),
                               lambda path, payload: post(rag, path, payload), judge)
    project_root = Path(__file__).resolve().parents[1]
    try:
        gold_path = Path(os.path.relpath(args.gold, start=project_root)).as_posix()
    except ValueError:
        # Windows paths on different drives have no relative representation.
        gold_path = "nicht relativ darstellbar"
    params.update(judge.metadata, gold_artifact_name=args.gold.name,
                  gold_artifact_path=gold_path, experiment_config_filename=args.config.name)
    configuration = dict(config=config, effective=params, rubric=STEPS,
                         prompts_applied=params["answer_model"] != "nicht angewendet")
    # An ambiguous create request must be investigated using its attempt tag.
    os.environ["MLFLOW_HTTP_REQUEST_MAX_RETRIES"] = "0"
    os.environ["MLFLOW_SUPPRESS_PRINTING_URL_TO_STDOUT"] = "true"
    from mlflow import MlflowClient

    client = MlflowClient(tracking_uri=args.tracking_uri)
    experiment = client.get_experiment_by_name(args.experiment)
    experiment_id = experiment.experiment_id if experiment else client.create_experiment(args.experiment)
    print(publish(client, experiment_id, params, metrics, configuration,
                  run_name=args.run_name, start_time=start_time))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m evaluate")
    commands = parser.add_subparsers(dest="command", required=True)
    gold = commands.add_parser("prepare-gold")
    gold.add_argument("--references", nargs="+", action="extend", type=Path)
    gold.add_argument("--reference", dest="references", action="append", type=Path)
    gold.add_argument("--embedding-set-id", required=True)
    gold.add_argument("--document-version", required=True)
    gold.add_argument("--output", required=True, type=Path)
    trial = commands.add_parser("run")
    trial.add_argument("--gold", required=True, type=Path)
    trial.add_argument("--config", required=True, type=Path)
    trial.add_argument("--experiment", default="rag-evaluation")
    trial.add_argument("--run-name")
    trial.add_argument("--tracking-uri", default=endpoint("MLFLOW_TRACKING_URI", 5001))
    args = parser.parse_args(argv)
    if args.command == "prepare-gold" and not args.references:
        gold.error("--reference or --references is required")
    try:
        if args.command == "prepare-gold":
            base = endpoint("VECTOR_API_BASE_URL", 5500)
            artifact = prepare(args.references, args.embedding_set_id, args.document_version,
                               lambda path, **params: get(base, path, **params))
            with args.output.open("x", encoding="utf-8") as output:
                json.dump(artifact, output, ensure_ascii=False, indent=2)
            print(args.output)
        else:
            run(args)
    except Exception as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
