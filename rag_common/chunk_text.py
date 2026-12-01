"""Common validation for stored chunk text and RAG context."""


def has_chunk_text(value):
    return isinstance(value, str) and bool(value.strip())
