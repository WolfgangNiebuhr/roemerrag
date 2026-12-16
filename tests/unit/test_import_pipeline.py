import hashlib
import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest
from langchain.text_splitter import RecursiveCharacterTextSplitter

from Ingest import chunk, enrich, pipeline


@pytest.fixture
def experiment(tmp_path):
    source = tmp_path / "rom.band1.txt"
    source.write_bytes(b"abcdefghijklmnopqrstuvwxyz")
    config = tmp_path / "config.json"
    config.write_text(json.dumps({
        "format_version": 1, "name": "test", "embedding_set_id": "test-v1",
        "chunking": {"strategy": "recursive", "parameters": {"size": 10, "overlap": 2}},
        "embedding": {"model": "embedding-model"},
    }), encoding="utf-8")
    return source, config


@pytest.mark.parametrize("blank", ["\t", " \t\r\n\v\f", "\u00a0\u2003\u3000"])
def test_import_excludes_blank_chunks_and_rejects_them_in_artifacts(
    experiment, tmp_path, monkeypatch, capsys, blank,
):
    source, config = experiment
    valid = "\t\u00a0Rom\n"
    monkeypatch.setitem(pipeline.CHUNKERS, "recursive", replace(
        pipeline.CHUNKERS["recursive"], execute=lambda *args, **kwargs: [blank, valid]))
    artifact = tmp_path / "chunks.json"
    chunk.main(["--file", str(source), "--config", str(config), "--output", str(artifact)])
    data = pipeline.read_json(artifact)
    assert data["chunks"] == [{"chunk_id": f"{source.stem}-1", "source_text": valid}]
    data["chunks"][0]["source_text"] = blank
    pipeline.write_json(artifact, data)
    with pytest.raises(SystemExit) as error:
        pipeline.main(["--from", "chunks", "--input", str(artifact),
                       "--config", str(config), "--output-dir", str(tmp_path / "output")])
    assert error.value.code == 2
    assert "Invalid artifact chunk" in capsys.readouterr().err
    assert not (tmp_path / "output").exists()


def test_chunk_only_and_reuse_with_no_keywords(experiment, tmp_path, monkeypatch):
    source, config = experiment
    monkeypatch.delenv("IMPORT_VECTOR_URL", raising=False)
    artifact = tmp_path / "chunks.json"
    calls = []

    def post(send, url, payload, timeout, status):
        calls.append((url, payload))
        if send is pipeline.requests.delete and url.endswith("/chunks"):
            return {"deleted": 0}
        if status == 200:
            return {"embeddings": [[3, 4] + [0] * 1022]}
        return {"message": "Vector stored"}

    monkeypatch.setattr(pipeline, "request_json", post)
    chunk.main(["--file", str(source), "--config", str(config), "--output", str(artifact)])
    assert calls == []
    data = pipeline.read_json(artifact)
    assert data["chunking"]["parameters"]["separators"] == list(pipeline.DEFAULT_SEPARATORS)
    assert data["source_version"] == hashlib.sha256(source.read_bytes()).hexdigest()
    assert [row["source_text"] for row in data["chunks"]] == [
        "abcdefghij", "ijklmnopqr", "qrstuvwxyz",
    ]
    source.unlink()
    # Version 1 artifacts written before separators were configurable remain usable.
    del data["chunking"]["parameters"]["separators"]
    pipeline.write_json(artifact, data)
    output = tmp_path / "run"
    assert pipeline.main(["--from", "chunks", "--input", str(artifact),
                          "--config", str(config), "--output-dir", str(output)]) == 0
    embedding_calls = [payload for url, payload in calls if url.endswith("/api/embed")]
    writes = [payload for url, payload in calls if url.endswith("/vectors")]
    assert all(payload["truncate"] is False for payload in embedding_calls)
    assert [payload["input"] for payload in embedding_calls] == [
        row["source_text"] for row in data["chunks"]
    ]
    for index, payload in enumerate(writes, 1):
        assert payload["chunk_id"] == f"rom.band1-{index}"
        assert payload["chunktext"] == embedding_calls[index - 1]["input"]
        assert payload["embedding_set_id"] == "test-v1"
        assert payload["vector"][:2] == [0.6, 0.8]
    assert len(writes) == 3
    assert {path.name for path in output.iterdir()} == {"chunks.json", "enriched.json"}
    assert not (output / "run.json").exists()


def test_registered_strategies_through_import_cli(experiment, tmp_path, monkeypatch, capsys):
    source, config = experiment
    settings = pipeline.read_json(config)
    settings["chunking"] = {"strategy": "test-limit", "parameters": {"limit": 4}}
    settings["enrichment"] = {"strategy": "test-label", "parameters": {"label": "Rom"}}
    pipeline.write_json(config, settings)

    def limit_parameters(params):
        pipeline.fields(params, "limit")
        limit = params.get("limit")
        pipeline.require(type(limit) is int and limit > 0, "Expected positive limit")
        return params

    def label_parameters(params):
        pipeline.fields(params, "label")
        pipeline.require(pipeline.nonempty(params.get("label")), "Expected label")
        return params

    monkeypatch.setitem(pipeline.CHUNKERS, "test-limit", pipeline.ChunkStrategy(
        lambda text, *, limit: [text[:limit]], limit_parameters))
    label = pipeline.EnrichmentStrategy(
        lambda text, *, label, ollama, timeout: (f"#{label}", None),
        label_parameters,
        lambda result: result.startswith("#"),
    )
    monkeypatch.setitem(pipeline.ENRICHERS, "test-label", label)

    embedded = []
    stored = []

    def request(send, url, payload, timeout, status):
        if send is pipeline.requests.delete:
            return {"deleted": 0}
        if url.endswith("/api/embed"):
            embedded.append(payload["input"])
            return {"embeddings": [[1.0] + [0.0] * (pipeline.VECTOR_DIMENSIONS - 1)]}
        stored.append(payload["chunktext"])
        return {"message": "Vector stored"}

    monkeypatch.setattr(pipeline, "request_json", request)
    chunks = tmp_path / "chunks.json"
    enriched = tmp_path / "enriched.json"
    chunk_args = ["--file", str(source), "--config", str(config), "--output", str(chunks)]
    enrich_args = ["--input", str(chunks), "--config", str(config), "--output", str(enriched)]
    chunk.main(chunk_args)
    assert enrich.main(enrich_args) == 0
    assert pipeline.read_json(chunks)["chunking"] == settings["chunking"]
    expected = pipeline.read_json(enriched)
    assert expected["enrichment"] == settings["enrichment"]
    assert [row["chunktext"] for row in expected["chunks"]] == ["#Rom\nabcd"]

    def import_args(name, *args):
        return [*args, "--config", str(config), "--output-dir", str(tmp_path / name)]

    for name, args in (
        ("full", ("--file", str(source))),
        ("reuse-chunks", ("--from", "chunks", "--input", str(chunks))),
        ("reuse-enriched", ("--from", "enriched", "--input", str(enriched))),
    ):
        assert pipeline.main(import_args(name, *args)) == 0
        assert pipeline.read_json(tmp_path / name / "enriched.json") == expected
    assert embedded == stored == ["#Rom\nabcd"] * 3
    monkeypatch.setattr(pipeline, "request_json",
                        lambda *args: pytest.fail("Unexpected external request"))

    settings["chunking"]["parameters"]["unexpected"] = True
    pipeline.write_json(config, settings)
    with pytest.raises(SystemExit) as error:
        chunk.main(chunk_args)
    assert error.value.code == 2
    with pytest.raises(SystemExit) as error:
        pipeline.main(import_args("bad-params", "--file", str(source)))
    assert error.value.code == 2
    del settings["chunking"]["parameters"]["unexpected"]
    settings["enrichment"]["parameters"]["label"] = "Latium"
    pipeline.write_json(config, settings)
    with pytest.raises(SystemExit) as error:
        pipeline.main(import_args("mismatch", "--from", "enriched", "--input", str(enriched)))
    assert error.value.code == 2
    assert "Incompatible enrichment" in capsys.readouterr().err

    settings["enrichment"]["parameters"]["label"] = "Rom"
    pipeline.write_json(config, settings)
    expected["chunks"][0].update(enrichment="Rom", chunktext="Rom\nabcd")
    pipeline.write_json(enriched, expected)
    with pytest.raises(SystemExit) as error:
        pipeline.main(import_args("bad-artifact", "--from", "enriched", "--input", str(enriched)))
    assert error.value.code == 2
    assert "Invalid artifact enrichment" in capsys.readouterr().err

    monkeypatch.setitem(pipeline.ENRICHERS, "test-label", replace(
        label, execute=lambda *args, **kwargs: ("Rom", None)))
    assert enrich.main(enrich_args) == 1
    assert pipeline.main(import_args("bad-result", "--file", str(source))) == 1


def test_keywords_are_recomputed_for_unstored_chunk(experiment, tmp_path, monkeypatch, capsys):
    source, config = experiment
    data = pipeline.read_json(config)
    data["enrichment"] = {"strategy": "keywords", "parameters": {"model": "keyword-model"}}
    config.write_text(json.dumps(data), encoding="utf-8")
    calls = []

    def post(send, url, payload, timeout, status):
        calls.append((url, payload))
        if url.endswith("/api/chat"):
            assert payload["model"] == "keyword-model"
            return {"message": {"content": "Rom"}}
        return {"embeddings": [[float("inf")] + [0] * 1023]}

    monkeypatch.setattr(pipeline, "request_json", post)
    failed = tmp_path / "failed"
    assert pipeline.main(["--file", str(source), "--config", str(config),
                          "--output-dir", str(failed)]) == 1
    assert len(calls) == 2
    assert calls[-1][1]["input"] == "Rom\nabcdefghij"
    assert "embedding at chunk 1 (ValueError). Continue with --start 1." in capsys.readouterr().err

    def retry(send, url, payload, timeout, status):
        if url.endswith("/api/chat"):
            return {"message": {"content": "Rom"}}
        if send is pipeline.requests.delete and url.endswith("/chunks"):
            return {"deleted": 0}
        if status == 200:
            assert payload["input"].startswith("Rom\n")
            return {"embeddings": [[1] + [0] * 1023]}
        assert payload["chunktext"].startswith("Rom\n")
        return {"message": "Vector stored"}

    monkeypatch.setattr(pipeline, "request_json", retry)
    assert pipeline.main(["--file", str(source), "--start", "1",
                          "--config", str(config), "--output-dir", str(tmp_path / "retry")]) == 0


@pytest.mark.parametrize("override", [
    {"chunking": {"strategy": "recursive", "parameters": {"size": 10, "overlap": 10}}},
    {"chunking": {"strategy": "recursive", "parameters": {"separators": ["", " "]}}},
    {"chunking": {"strategy": "recursive", "parameters": {"separators": []}}},
    {"chunking": {"strategy": "recursive", "parameters": {"separators": [42, ""]}}},
    {"enrichment": {"strategy": "keywords", "parameters": {"prompt": "unknown"}}},
    {"embedding": {"model": "x", "dimensions": 768}},
    {"embedding": {"model": "x", "normalize": False}},
])
def test_invalid_configuration_stops_before_import(experiment, tmp_path, override):
    source, config = experiment
    config.write_text(json.dumps({**pipeline.read_json(config), **override}), encoding="utf-8")
    output = tmp_path / "run"
    with pytest.raises(SystemExit) as error:
        pipeline.main(["--file", str(source), "--config", str(config), "--output-dir", str(output)])
    assert error.value.code == 2
    assert not output.exists()


def test_make_chunks_filters_empty_output_before_numbering(experiment, monkeypatch):
    source, config_path = experiment
    config = pipeline.resolve_config(pipeline.read_json(config_path))
    chunks = [None, "", "  ", " \n\r ", " \r\nRom  ", "\t", "Karthago"]
    monkeypatch.setitem(pipeline.CHUNKERS, "recursive", replace(
        pipeline.CHUNKERS["recursive"], execute=lambda source, **parameters: iter(chunks)))

    artifact = pipeline.make_chunks(source, config)

    assert artifact["chunks"] == [
        {"chunk_id": f"{source.stem}-{index}", "source_text": text}
        for index, text in enumerate((" \r\nRom  ", "Karthago"), 1)
    ]
    pipeline.validate_artifact(artifact, "chunks", config)

    del chunks[4:]
    with pytest.raises(ValueError, match="Source has no document ID or text chunks"):
        pipeline.make_chunks(source, config)


def test_snowflake_arctic_embed_v1_matches_langchain_chunk_boundaries(tmp_path):
    ingest = Path(pipeline.__file__).parent
    config = pipeline.resolve_config(
        pipeline.read_json(ingest / "experiments" / "snowflake-arctic-embed-v1.json"))
    source = tmp_path / "roman.txt"
    source.write_bytes((
        ("Rom. Karthago und die italischen Gemeinschaften. " * 15 + "\r\n") * 4
        + "\r\n" + "Mittelmeer " * 250 + "x" * 1200
    ).encode("utf-8"))
    actual = [row["source_text"] for row in pipeline.make_chunks(source, config)["chunks"]]
    assert len(actual) > 1
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    assert actual == splitter.split_text(source.read_text(encoding="utf-8"))
    with pytest.raises(ValueError, match="Incompatible artifact chunking"):
        pipeline.validate_artifact(
            pipeline.make_chunks(source, config), "chunks",
            pipeline.resolve_config(pipeline.read_json(ingest / "experiments" / "test-recursive-1000.json")),
        )


@pytest.mark.parametrize("failure", ["embedding", "storage", "cleanup"])
def test_start_hint_retries_first_unconfirmed_chunk(experiment, tmp_path, monkeypatch, failure, capsys):
    source, config = experiment
    embedded = []
    writes = []
    trims = []
    interrupted = True

    def post(send, url, payload, timeout, status):
        if send is pipeline.requests.delete and url.endswith("/chunks"):
            trims.append(payload)
            if interrupted and failure == "cleanup":
                raise pipeline.requests.Timeout()
            return {"deleted": 2}
        if url.endswith("/api/embed"):
            embedded.append(payload["input"])
            if interrupted and failure == "embedding" and len(embedded) == 2:
                raise pipeline.requests.Timeout()
            return {"embeddings": [[1] + [0] * 1023]}
        writes.append(payload["chunk_id"])
        if interrupted and failure == "storage" and len(writes) == 2:
            raise pipeline.requests.Timeout("private provider details")
        return {"message": "Vector stored"}

    monkeypatch.setattr(pipeline, "request_json", post)
    output = tmp_path / "first"
    assert pipeline.main(["--file", str(source), "--config", str(config),
                          "--output-dir", str(output)]) == 1
    start = 4 if failure == "cleanup" else 2
    stderr = capsys.readouterr().err
    assert f"{failure} at chunk {start} (Timeout). Continue with --start {start}." in stderr
    assert bool(trims) == (failure == "cleanup")
    assert "private provider details" not in stderr
    assert not (output / "run.json").exists()

    embedded.clear()
    writes.clear()
    interrupted = False
    retry = tmp_path / "retry"
    assert pipeline.main(["--file", str(source), "--start", str(start), "--config", str(config),
                          "--output-dir", str(retry)]) == 0
    assert writes == ([] if failure == "cleanup" else ["rom.band1-2", "rom.band1-3"])
    assert embedded == ([] if failure == "cleanup" else ["ijklmnopqr", "qrstuvwxyz"])
    assert trims[-1] == {"embedding_set_id": "test-v1", "document_id": "rom.band1", "from": 4}


def test_cleanup_retry_requires_new_output_directory(experiment, tmp_path, monkeypatch, capsys):
    source, config = experiment
    calls = []
    cleanup_unavailable = True

    def request(send, url, payload, timeout, status):
        calls.append((send, payload))
        if send is pipeline.requests.delete:
            if cleanup_unavailable:
                raise pipeline.requests.Timeout()
            return {"deleted": 0}
        if url.endswith("/api/embed"):
            return {"embeddings": [[1] + [0] * 1023]}
        return {"message": "Vector stored"}

    monkeypatch.setattr(pipeline, "request_json", request)
    args = ["--file", str(source), "--config", str(config)]
    original = tmp_path / "original"
    assert pipeline.main([*args, "--output-dir", str(original)]) == 1
    message = capsys.readouterr().err
    assert "cleanup at chunk 4 (Timeout). Continue with --start 4." in message
    assert "Choose a new path with --output-dir." in message
    artifact = (original / "chunks.json").read_bytes()

    calls.clear()
    resume = [*args, "--start", "4", "--output-dir"]
    assert pipeline.main([*resume, str(original)]) == 1
    message = capsys.readouterr().err
    assert f"Output path already exists: {original}." in message
    assert "Choose a new path with --output-dir." in message
    assert "Continue with" not in message
    assert calls == []
    assert (original / "chunks.json").read_bytes() == artifact

    cleanup_unavailable = False
    assert pipeline.main([*resume, str(tmp_path / "retry")]) == 0
    assert calls == [(pipeline.requests.delete, {
        "embedding_set_id": "test-v1", "document_id": "rom.band1", "from": 4,
    })]


@pytest.mark.parametrize("start", ["0", "5"])
def test_invalid_start(experiment, tmp_path, start):
    source, config = experiment
    with pytest.raises(SystemExit) as error:
        pipeline.main(["--file", str(source), "--start", start, "--config", str(config),
                       "--output-dir", str(tmp_path / "invalid")])
    assert error.value.code == 2


def test_enrichment_variants_share_chunks_and_can_be_imported(experiment, tmp_path, monkeypatch):
    source, config = experiment
    original = pipeline.read_json(config)
    chunks = tmp_path / "chunks.json"
    chunk.main(["--file", str(source), "--config", str(config), "--output", str(chunks)])
    calls = []

    def chat_only(send, url, payload, timeout, status):
        assert url.endswith("/api/chat")
        calls.append(payload)
        return {"message": {"content": "Rom, Karthago"}, "total_duration": 200_000_000,
                "prompt_eval_count": 12, "eval_count": 5}

    monkeypatch.setattr(pipeline, "request_json", chat_only)
    artifacts = []
    for model, prompt in (("model-a", "keywords-v1"), ("model-b", "keywords-v1"),
                          ("model-b", "keywords-v2")):
        strategy = {"strategy": "keywords", "parameters": {"model": model, "prompt": prompt}}
        pipeline.write_json(config, {**original, "enrichment": strategy, "embedding": None})
        output = tmp_path / f"{model}-{prompt}" / "enriched.json"
        assert enrich.main(["--input", str(chunks), "--config", str(config),
                            "--output", str(output)]) == 0
        artifact = pipeline.read_json(output)
        artifacts.append(artifact)
        assert artifact["enrichment"] == strategy
        for row in artifact["chunks"]:
            assert row["chunktext"] == "Rom, Karthago\n" + row["source_text"]
            metrics = row["enrichment_metrics"]
            assert metrics["request_seconds"] >= 0
            assert metrics["total_duration"] == 200_000_000
            assert metrics["prompt_eval_count"] == 12
            assert metrics["eval_count"] == 5
            assert metrics["load_duration"] is None
    chunks_count = len(pipeline.read_json(chunks)["chunks"])
    assert len(calls) == 3 * chunks_count
    assert calls[0]["model"] != calls[chunks_count]["model"]
    assert calls[0]["messages"] == calls[chunks_count]["messages"]
    assert calls[chunks_count]["messages"] != calls[2 * chunks_count]["messages"]
    assert [a["source_version"] for a in artifacts] == [pipeline.read_json(chunks)["source_version"]] * 3

    pipeline.write_json(config, {**original, "enrichment": artifacts[-1]["enrichment"]})

    def embed_and_store(send, url, payload, timeout, status):
        if send is pipeline.requests.delete and url.endswith("/chunks"):
            return {"deleted": 0}
        if status == 200:
            assert payload["input"].startswith("Rom, Karthago\n")
            return {"embeddings": [[1.0] + [0.0] * 1023]}
        assert payload["chunktext"].startswith("Rom, Karthago\n")
        return {"message": "Vector stored"}

    monkeypatch.setattr(pipeline, "request_json", embed_and_store)
    assert pipeline.main(["--from", "enriched", "--input", str(output), "--config", str(config),
                          "--output-dir", str(tmp_path / "import")]) == 0


def test_custom_prompt_and_failed_enrichment_leave_no_artifact(experiment, tmp_path, monkeypatch):
    source, config = experiment
    settings = pipeline.read_json(config)
    settings["enrichment"] = {"strategy": "keywords", "parameters": {
        "prompt": "trial-1", "system_prompt": "Extrahiere nur Ortsnamen.",
    }}
    pipeline.write_json(config, settings)
    chunks = tmp_path / "chunks.json"
    chunk.main(["--file", str(source), "--config", str(config), "--output", str(chunks)])
    output = tmp_path / "enriched.json"

    def empty_chat(send, url, payload, timeout, status):
        assert url.endswith("/api/chat")
        assert payload["messages"] == [
            {"role": "system", "content": "Extrahiere nur Ortsnamen."},
            {"role": "user", "content": "abcdefghij"},
        ]
        return {"message": {"content": ""}}

    monkeypatch.setattr(pipeline, "request_json", empty_chat)
    assert enrich.main(["--input", str(chunks), "--config", str(config),
                        "--output", str(output)]) == 1
    assert not output.exists()



@pytest.mark.parametrize("phase", ["storage", "cleanup"])
def test_import_cli_correlates_vector_failure(experiment, tmp_path, monkeypatch, capsys, phase):
    source, config = experiment
    received = []

    def send(url, *, json, timeout, allow_redirects, headers):
        received.append(headers["X-Request-ID"])
        if url.endswith("/api/embed"):
            return SimpleNamespace(status_code=200, headers={}, json=lambda: {
                "embeddings": [[1] + [0] * 1023],
            })
        if url.endswith("/vectors") and phase == "cleanup":
            return SimpleNamespace(status_code=201, headers={}, json=lambda: {"message": "Vector stored"})
        return SimpleNamespace(status_code=503, headers={"X-Request-ID": received[-1]}, json=lambda: {
            "type": "urn:rag:problem:dependency-unavailable", "detail": "private provider detail",
        })

    monkeypatch.setattr(pipeline.requests, "post", send)
    monkeypatch.setattr(pipeline.requests, "delete", send)
    assert pipeline.main(["--file", str(source), "--config", str(config),
                          "--output-dir", str(tmp_path / "attempt")]) == 1
    stderr = capsys.readouterr().err
    assert f"failed in {phase}" in stderr
    assert f"HTTP 503, request_id={received[-1]}" in stderr
    assert "type=urn:rag:problem:dependency-unavailable" in stderr
    assert "private provider detail" not in stderr
    assert f"--start {1 if phase == 'storage' else 4}" in stderr
    assert len(set(received)) == len(received)
