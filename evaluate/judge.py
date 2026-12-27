import json
import os
from importlib.metadata import version

import requests

from .gold import require

MODEL = "gemma4:e4b"
RUBRIC_VERSION = "1"
STEPS = [
    "Prüfe, welche eigenständigen Aussagen der Soll-Antwort die Ist-Antwort sinngemäß richtig wiedergibt. "
    "Berücksichtige fehlende oder widersprochene Soll-Aussagen.",
    "Prüfe jede Tatsachenbehauptung der Ist-Antwort einschließlich Zusätzen allein gegen den übergebenen "
    "Quellenkontext. Eine im Kontext unbelegte Aussage gilt als ungestützt, auch wenn sie dem Kontext nicht widerspricht.",
    "Gewichte Soll-Abdeckung und Quellenstützung gleich. Bei gleicher Soll-Abdeckung muss geringere Quellenstützung "
    "zu einer streng niedrigeren Note führen. Bei gleicher Quellenstützung muss geringere Soll-Abdeckung "
    "zu einer streng niedrigeren Note führen.",
]


class AnswerJudge:
    def __init__(self, base_url):
        os.environ["DEEPEVAL_TELEMETRY_OPT_OUT"] = "YES"
        from deepeval.metrics import GEval
        from deepeval.models import DeepEvalBaseLLM
        from deepeval.test_case import LLMTestCase, LLMTestCaseParams

        class OllamaJudge(DeepEvalBaseLLM):
            def load_model(self):
                return MODEL

            def get_model_name(self):
                return MODEL

            def generate(self, prompt, schema=None):
                response = requests.post(base_url.rstrip("/") + "/api/generate", json={
                    "model": MODEL, "prompt": prompt, "stream": False, "format": "json",
                    "truncate": False, "shift": False, "options": {"temperature": 0},
                }, timeout=300)
                response.raise_for_status()
                result = response.json()
                require(result.get("done_reason") != "length", "Ollama-Ausgabegrenze")
                content = result["response"]
                if schema is not None:
                    return schema.model_validate(json.loads(content))
                return content

            async def a_generate(self, prompt, schema=None):
                return self.generate(prompt, schema)

        self.case = LLMTestCase
        self.metric = GEval(
            name="Answer Correctness", model=OllamaJudge(MODEL), async_mode=False,
            evaluation_steps=STEPS,
            evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.EXPECTED_OUTPUT,
                               LLMTestCaseParams.ACTUAL_OUTPUT, LLMTestCaseParams.RETRIEVAL_CONTEXT],
        )
        self.metadata = dict(judge_model=MODEL, rubric_version=RUBRIC_VERSION, deepeval_version=version("deepeval"))

    def __call__(self, question, answer, context):
        self.metric.measure(self.case(input=question["frage"], expected_output=question["antwort"],
                                      actual_output=answer, retrieval_context=[context]))
        score = self.metric.score
        require(type(score) in (float, int) and 0 <= score <= 1, "G-Eval score")
        return score
