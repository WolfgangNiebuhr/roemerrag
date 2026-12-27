import hashlib
import json
import re
from datetime import datetime, timezone
from urllib.parse import quote


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def require(condition, field):
    if not condition:
        raise ValueError(f"{field}: ungueltiger Wert")


def fields(value, names, field):
    require(type(value) is dict, field)
    expected = set(names.split())
    missing, unknown = sorted(expected - value.keys()), sorted(value.keys() - expected)
    if missing or unknown:
        raise ValueError(f"{field}: fehlende Felder {missing}, unbekannte Felder {unknown}")


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def ids(value):
    return isinstance(value, list) and all(map(nonempty, value)) and len(value) == len(set(value))


def normalize(text):
    return " ".join(text.lower().replace("…", "...").split())


def validate(artifact):
    fields(artifact, "format_version created_at embedding_set_id document_version references questions", "Artefakt")
    require(type(artifact["format_version"]) is int and artifact["format_version"] == 1, "format_version")
    stamp = artifact["created_at"]
    require(nonempty(stamp) and stamp.endswith("Z"), "created_at")
    try:
        datetime.fromisoformat(stamp)
    except ValueError as exc:
        raise ValueError("created_at: ungueltiger UTC-Zeitstempel") from exc
    for name in ("embedding_set_id", "document_version"):
        require(nonempty(artifact[name]), name)
    references = set()
    for name in ("references", "questions"):
        require(type(artifact[name]) is list and artifact[name], name)
    for ref in artifact["references"]:
        fields(ref, "file sha256", "references")
        digest = ref["sha256"]
        require(nonempty(digest) and re.fullmatch("[0-9a-f]{64}", digest) and digest not in references,
                "references.sha256")
        require(nonempty(ref["file"]), "references.file")
        references.add(digest)
    seen_ids, seen_questions = set(), set()
    for q in artifact["questions"]:
        fields(q, "question_id reference_sha256 question_index kapitel frage antwort belege gold_chunk_ids", "questions")
        for name in ("question_id", "reference_sha256", "kapitel", "frage", "antwort"):
            require(nonempty(q[name]), name)
        index = q["question_index"]
        require(type(index) is int and index >= 0, "question_index")
        digest, qid = q["reference_sha256"], q["question_id"]
        require(digest in references and qid == f"{digest}:{index}" and qid not in seen_ids, "question_id")
        seen_ids.add(qid)
        require(type(q["belege"]) is list and q["belege"], "belege")
        passages, union = set(), set()
        for evidence in q["belege"]:
            fields(evidence, "text chunk_ids", "belege")
            require(nonempty(evidence["text"]), "belege.text")
            normalized = normalize(evidence["text"])
            require(normalized not in passages and normalized.replace("...", "").strip(), "belege.text")
            passages.add(normalized)
            require(ids(evidence["chunk_ids"]), "belege.chunk_ids")
            union.update(evidence["chunk_ids"])
        require(ids(q["gold_chunk_ids"]) and set(q["gold_chunk_ids"]) == union, "gold_chunk_ids")
        key = (q["kapitel"], q["frage"], q["antwort"], tuple(e["text"] for e in q["belege"]))
        require(key not in seen_questions, "questions: doppelter Eintrag")
        seen_questions.add(key)
    return artifact


def match_chunks(text, get, set_id, cache):
    require(nonempty(text), "beleg")
    parts = [part.strip() for part in re.split(r"\.{3}|…", text) if part.strip()]
    require(parts, "beleg")
    words = " ".join(parts).split()
    escaped = [re.sub(r"([\\%_])", r"\\\1", word) for word in words]
    pattern = "%" + "%".join(escaped) + "%"
    candidates = get("/find", query=pattern, embedding_set_id=set_id)["chunk_ids"]
    matcher = re.compile(".*".join(re.escape(normalize(part)) for part in parts))
    matched = []
    for chunk_id in dict.fromkeys(candidates):
        if chunk_id not in cache:
            cache[chunk_id] = get("/chunks/" + quote(chunk_id, safe=""), embedding_set_id=set_id)["chunktext"]
        if matcher.search(normalize(cache[chunk_id])):
            matched.append(chunk_id)
    return matched


def prepare(files, set_id, version, get):
    artifact = dict(format_version=1, created_at=timestamp(), embedding_set_id=set_id,
                    document_version=version, references=[], questions=[])
    cache = {}
    for path in files:
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        try:
            rows = json.loads(raw)
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from exc
        require(isinstance(rows, list) and rows, str(path))
        artifact["references"].append(dict(file=path.name, sha256=digest))
        for index, row in enumerate(rows):
            fields(row, "kapitel frage antwort beleg", f"{path}[{index}]")
            texts = row["beleg"]
            if isinstance(texts, str):
                texts = [texts]
            require(isinstance(texts, list) and texts, "beleg")
            evidence = [dict(text=t, chunk_ids=match_chunks(t, get, set_id, cache)) for t in texts]
            artifact["questions"].append(dict(
                question_id=f"{digest}:{index}", reference_sha256=digest, question_index=index,
                kapitel=row["kapitel"], frage=row["frage"], antwort=row["antwort"], belege=evidence,
                gold_chunk_ids=sorted({cid for item in evidence for cid in item["chunk_ids"]}),
            ))
    return validate(artifact)
