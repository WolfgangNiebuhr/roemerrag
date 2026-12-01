"""Vector API input constraints used by the Vector API and its RAG client."""
import math
import struct


VECTOR_DIMENSIONS = 1024


class VectorInputError(ValueError):
    def __init__(self, field, detail):
        self.field = field
        super().__init__(detail)


def parse_search_options(data, default_count):
    metric = data.get('metric', 'euclidean')
    if not isinstance(metric, str) or metric not in ('euclidean', 'cosine'):
        raise VectorInputError('metric', 'metric muss euclidean oder cosine sein.')
    count = data.get('num_results', default_count)
    if type(count) is not int or not 1 <= count <= 100:
        raise VectorInputError('num_results', 'num_results muss eine ganze Zahl zwischen 1 und 100 sein.')
    return metric, count


def validate_components(value, dimensions):
    if not isinstance(value, list):
        raise VectorInputError('vector', 'vector muss eine JSON-Zahlenliste sein.')
    if len(value) != dimensions:
        raise VectorInputError('vector', f'vector muss genau {dimensions} Zahlen enthalten.')
    try:
        valid = all(type(x) in (int, float) and math.isfinite(x) for x in value)
    except OverflowError:
        valid = False
    if not valid:
        raise VectorInputError('vector', 'vector muss endliche Zahlen enthalten.')


def parse_vector(value, *, dimensions, require_nonzero=False):
    validate_components(value, dimensions)
    format_string = f'={dimensions}f'
    try:
        converted = struct.unpack(format_string, struct.pack(format_string, *value))
    except (OverflowError, struct.error) as error:
        raise VectorInputError('vector', 'vector muss in float32 endlich darstellbar sein.') from error
    if not all(map(math.isfinite, converted)):
        raise VectorInputError('vector', 'vector muss in float32 endlich darstellbar sein.')
    if require_nonzero and not any(converted):
        raise VectorInputError('vector', 'vector muss nach der float32-Konvertierung eine positive Norm haben.')
    # Avoid underflow during the database cast while preserving ordinary values.
    return [original if rounded else 0.0 for original, rounded in zip(value, converted)]


def embedding_norm(vector, *, dimensions):
    """Validate an Ollama embedding before normalization."""
    validate_components(vector, dimensions)
    norm = math.hypot(*vector)
    if not math.isfinite(norm) or norm <= 0:
        raise VectorInputError("vector", "Das Embedding muss eine positive, endliche Norm haben.")
    return norm
