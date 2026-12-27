import copy
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from evaluate.__main__ import main
from evaluate.run import evaluate
from evaluate.tracking import publish


def test_prepare_gold_from_cli(tmp_path, monkeypatch):
    reference = tmp_path / "references.json"
    reference.write_text(json.dumps([
        dict(kapitel="I", frage="Meer?", antwort="Verbindung", beleg=[
            "das mannigfaltige Meer … siedelten ... Völker",
            "die drei Teile",
        ]),
        dict(kapitel="I", frage="Wer?", antwort="Unklar", beleg="kein Beleg"),
    ]), encoding="utf-8")
    chunks = {"A": "das mannigfaltige Meer", "B": "die drei\nTeile", "C": "siedelten Völker",
              "D": "die drei zusätzlichen Teile"}

    def get(base, path, **params):
        assert params["embedding_set_id"] == "test"
        if path == "/find":
            return {"chunk_ids": list(chunks)}
        return {"chunktext": chunks[path.rsplit("/", 1)[1]]}

    monkeypatch.setattr("evaluate.__main__.get", get)
    output = tmp_path / "gold.json"
    assert main(["prepare-gold", "--references", str(reference), "--output", str(output),
                 "--embedding-set-id", "test", "--document-version", "v1"]) == 0
    first, second = json.loads(output.read_bytes())["questions"]
    assert first["gold_chunk_ids"] == ["B"]
    assert first["belege"][0]["chunk_ids"] == []
    assert second["gold_chunk_ids"] == []


@pytest.mark.parametrize("rerank,expected", [(False, 0), (True, 0.5)])
def test_rank_limits_and_all_question_answer_mean(rerank, expected):
    config = dict(name="test", embedding_set_id="test", embedding_model="embed",
                  metric="cosine", num_results=20, top_k=1,
                  reranking=dict(enabled=rerank, model="rank"),
                  generation=dict(model="answer", system_prompt="System", user_prompt="{context}"))
    questions = [
        dict(question_id=str(index), frage=str(index), antwort="Soll", gold_chunk_ids=gold,
             belege=[dict(chunk_ids=gold)])
        for index, gold in enumerate([["gold"], ["missing"], []])
    ]
    artifact = dict(embedding_set_id="test", document_version="v1", questions=questions,
                    references=[dict(sha256="0" * 64)])
    hit = dict(chunk_id="gold", chunktext="Hannibal überquerte damals die Alpen")
    other = dict(chunk_id="other", chunktext="anderer Beleg")

    def post(path, payload):
        if path.endswith("/retrieve"):
            return dict(results=[other, hit] if payload["query"] == "0" else (
                [] if payload["query"] == "1" else [other]),
                embedding_model="embed", timings=dict(retrieval_duration=1))
        if path.endswith("/rerank"):
            assert payload["top_k"] == 1
            return dict(results=list(reversed(payload["results"])), reranker="rank",
                        timings=dict(reranking_duration=2))
        results = payload["results"]
        assert results == {"0": [hit if rerank else other], "1": [], "2": [other]}[payload["query"]]
        return dict(chunks=[row["chunk_id"] for row in results], status="ok" if results else "no_context",
                    answer_model="answer", response="Ist", timings=dict(generation_duration=3))

    judge = Mock(side_effect=[0.8, 0.6])
    get = lambda path: {"configuredModels": {"embedding": "embed"}}
    params, metrics = evaluate(config, artifact, get, post, judge,
                               extra_metrics=[lambda artifact, config: ("additional", 0.25)])
    assert metrics["mrr"] == metrics["recall_at_1"] == expected
    assert metrics["answer_correctness"] == pytest.approx(1.4 / 3)
    assert metrics["no_context_count"] == 1
    assert metrics["additional"] == 0.25
    assert params["retrieval_evaluable_count"] == 2
    assert judge.call_args_list[0].args[2] == (hit if rerank else other)["chunktext"]
    assert ("avg_reranking_duration_seconds" in metrics) == rerank


@pytest.mark.parametrize("failure", [None, "metric", "artifact", "lost_finish"])
def test_tracking_readback(failure):
    client = Mock()
    state = SimpleNamespace(info=SimpleNamespace(run_id="run", status="RUNNING"),
                            data=SimpleNamespace(params={}, metrics={}))
    client.create_run.return_value = client.get_run.return_value = state
    client.log_param.side_effect = lambda _, key, value, **kw: state.data.params.update({key: value})
    client.log_metric.side_effect = lambda _, key, value, **kw: state.data.metrics.update({key: value})
    client.log_artifact.side_effect = lambda _, name: setattr(state, "artifact", Path(name).read_bytes())

    def readback(_):
        result = copy.deepcopy(state)
        if failure == "metric":
            result.data.metrics.pop("recall_at_5")
        return result

    def download(_, name, directory):
        path = Path(directory) / name
        path.write_bytes(b"wrong" if failure == "artifact" else state.artifact)
        return path

    def finish(_, status):
        state.info.status = status
        if failure == "lost_finish":
            raise TimeoutError

    client.get_run.side_effect = readback
    client.download_artifacts.side_effect = download
    client.set_terminated.side_effect = finish
    if failure in ("metric", "artifact"):
        with pytest.raises(RuntimeError, match="run_id=run"):
            publish(client, "test", {"top_k": 5}, {"mrr": None, "recall_at_5": 0}, {})
        client.set_terminated.assert_not_called()
    else:
        assert publish(client, "test", {"top_k": 5}, {"mrr": None, "recall_at_5": 0}, {}) == "run"
        assert state.info.status == "FINISHED"
    assert state.data.metrics == {"recall_at_5": 0}
    assert state.data.params["mrr_status"] == "nicht bewertbar"
    assert "additional" not in state.data.metrics
    client.create_run.assert_called_once()

@pytest.mark.parametrize("reason,status", [("stop", 200), ("length", 502)])
def test_generation_context_boundary_at_transport(monkeypatch, reason, status):
    from rag.app import app

    upstream = Mock(return_value=Mock(status_code=200, json=Mock(return_value={
        "model": "answer", "response": "Text", "done_reason": reason,
    })))
    monkeypatch.setattr("rag.app.upstream_post", upstream)
    monkeypatch.setattr("rag.generation.resolve_ollama_base_url", lambda: "http://ollama")
    response = app.test_client().post("/evaluate/generate", json={
        "query": "q", "results": [{"chunk_id": "id", "chunktext": "source"}], "answer_model": "answer",
        "system_prompt": "System", "user_prompt": "{question}\n{context}",
    }, headers={"X-RAG-Evaluation-Strict-Context": "true"})
    assert response.status_code == status
    payload = upstream.call_args.args[1]
    assert payload["truncate"] is payload["shift"] is False
    assert payload["prompt"] == "q\nsource"

def test_no_context_for_entire_dataset():
    config = dict(name="test", embedding_set_id="test", embedding_model="embed",
                  metric="cosine", num_results=10, top_k=5,
                  reranking=dict(enabled=True, model="rank"),
                  generation=dict(model="answer", system_prompt="System", user_prompt="{context}"))
    question = dict(question_id="q", frage="Frage", gold_chunk_ids=[], belege=[dict(chunk_ids=[])])
    artifact = dict(embedding_set_id="test", document_version="v1", questions=[question],
                    references=[dict(sha256="0" * 64)])
    get = Mock(return_value={"configuredModels": {"embedding": "embed"}})
    post = Mock(side_effect=[
        dict(results=[], embedding_model="embed", timings=dict(retrieval_duration=1)),
        dict(chunks=[], response="Ersatzantwort", status="no_context", timings=dict(generation_duration=0.1)),
    ])
    judge = Mock()
    params, metrics = evaluate(config, artifact, get, post, judge)
    assert metrics["mrr"] is metrics["recall_at_5"] is None
    assert metrics["answer_correctness"] == 0
    assert metrics["no_context_count"] == 1
    assert "avg_reranking_duration_seconds" not in metrics
    assert params["answer_model"] == params["reranker_model"] == "nicht angewendet"
    assert [call.args[0] for call in post.call_args_list] == ["/evaluate/retrieve", "/evaluate/generate"]
    judge.assert_not_called()

def test_documented_cli_accepts_repeatable_references_and_run_name(tmp_path, monkeypatch):
    first, second = tmp_path / "first.json", tmp_path / "second.json"
    output = tmp_path / "gold.json"
    prepare = Mock(return_value={})
    monkeypatch.setattr("evaluate.__main__.prepare", prepare)
    assert main(["prepare-gold", "--reference", str(first), "--reference", str(second),
                 "--embedding-set-id", "test", "--document-version", "v1", "--output", str(output)]) == 0
    assert prepare.call_args.args[0] == [first, second]
    run = Mock()
    monkeypatch.setattr("evaluate.__main__.run", run)
    assert main(["run", "--gold", str(output), "--config", str(first), "--run-name", "Baseline"]) == 0
    assert run.call_args.args[0].run_name == "Baseline"

def test_tracking_rejects_a_different_run_start():
    client = Mock()
    state = SimpleNamespace(info=SimpleNamespace(run_id="run", start_time=4_000))
    client.create_run.return_value = client.get_run.return_value = state

    with pytest.raises(RuntimeError, match="MLflow start_time"):
        publish(client, "test", {}, {}, {}, start_time=1_000)

    assert client.create_run.call_args.kwargs["start_time"] == 1_000
    client.set_terminated.assert_not_called()
