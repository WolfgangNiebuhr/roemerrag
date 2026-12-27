import json

import pytest

from common import request
from evaluate.__main__ import main


@pytest.mark.podman
def test_prepare_gold_from_real_vector_api(vector_url, test_id, tmp_path, monkeypatch):
    monkeypatch.setenv("VECTOR_API_BASE_URL", vector_url)
    texts = [
        "Hannibal\nüberquerte mit seinem Heer die Alpen. Anteil 20%_x.",
        "Hannibal später überquerte die Alpen. Anteil 20ZZx.",
        "Der erste Teil.",
        "Der zweite Teil.",
    ]
    for index, text in enumerate(texts):
        request(vector_url, "/vectors", "POST", {
            "embedding_set_id": test_id, "chunk_id": f"{test_id}-{index}",
            "chunktext": text, "vector": [1.0] + [0.0] * 1023,
        }, 201)
    references = []
    for index, evidence in enumerate([
        ["Hannibal überquerte … die Alpen", "Anteil 20%_x."],
        ["Der erste Teil ... Der zweite Teil"],
    ]):
        reference = tmp_path / f"references-{index}.json"
        reference.write_text(json.dumps([
            dict(kapitel="I", frage=f"Frage {index}?", antwort="Soll-Antwort", beleg=evidence),
        ]), encoding="utf-8")
        references.append(str(reference))
    output = tmp_path / "v1.gold.json"
    assert main(["prepare-gold", "--references", *references, "--output", str(output),
                 "--embedding-set-id", test_id, "--document-version", "v1"]) == 0
    artifact = json.loads(output.read_bytes())
    first, second = artifact["questions"]
    assert first["gold_chunk_ids"] == [f"{test_id}-0"]
    assert all(item["chunk_ids"] == [f"{test_id}-0"] for item in first["belege"])
    assert second["gold_chunk_ids"] == []
