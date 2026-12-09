"""What GeminiProcessor needs from the google-genai SDK, and from a response.

The processor had no coverage at all, so a major SDK bump could pass the whole
suite and break translation in production only. These tests make no network
call: the first pins the SDK surface the processor calls, the second drives
process() through a stub client to cover the parsing it does on the way out.
"""

from __future__ import annotations

import json
import unittest
from types import SimpleNamespace

from google import genai
from google.genai import types

from services.prana_api.google_services import GeminiProcessor


class GenaiSurfaceTests(unittest.TestCase):
    def test_client_accepts_the_vertex_arguments_the_processor_passes(self) -> None:
        import inspect

        parameters = set(inspect.signature(genai.Client.__init__).parameters)
        self.assertLessEqual({"vertexai", "project", "location"}, parameters)

    def test_audio_parts_are_built_from_raw_bytes(self) -> None:
        part = types.Part.from_bytes(data=b"RIFF....", mime_type="audio/wav")
        self.assertEqual(part.inline_data.mime_type, "audio/wav")

    def test_the_generation_config_keeps_every_option_the_processor_sets(self) -> None:
        config = types.GenerateContentConfig(
            system_instruction="x",
            thinking_config=types.ThinkingConfig(thinking_level=types.ThinkingLevel.LOW),
            max_output_tokens=4096,
            response_mime_type="application/json",
            response_schema={"type": "OBJECT", "properties": {}},
        )
        self.assertEqual(config.thinking_config.thinking_level, types.ThinkingLevel.LOW)
        self.assertEqual(config.response_mime_type, "application/json")
        self.assertEqual(config.max_output_tokens, 4096)


class _StubModels:
    def __init__(self, response):
        self._response = response
        self.calls: list[dict] = []

    def generate_content(self, *, model, contents, config):
        self.calls.append({"model": model, "contents": contents, "config": config})
        return self._response


class GeminiProcessorResponseTests(unittest.TestCase):
    def _processor(self, response) -> GeminiProcessor:
        processor = GeminiProcessor.__new__(GeminiProcessor)
        processor.settings = SimpleNamespace(
            gemini_model="gemini-test",
            input_cost_per_million_tokens=1.0,
            output_cost_per_million_tokens=2.0,
        )
        processor.client = SimpleNamespace(models=_StubModels(response))
        return processor

    @staticmethod
    def _response(payload: dict):
        return SimpleNamespace(
            text=json.dumps(payload),
            candidates=[SimpleNamespace(avg_logprobs=None)],
            usage_metadata=SimpleNamespace(
                prompt_token_count=1000, candidates_token_count=500
            ),
        )

    def test_a_response_becomes_a_result_with_confidence_and_cost(self) -> None:
        payload = {
            "detected_language": "en",
            "transcript_raw": "mayday",
            "transcript_restored": "Mayday",
            "translation": "Cuu nan",
            "confidence": 0.82,
        }
        processor = self._processor(self._response(payload))
        result = processor.process(b"RIFF", "vi", "session-1", 7, "req-1")

        self.assertEqual(result.response.translation, "Cuu nan")
        self.assertEqual(result.response.audio_file, "session-1_0007.wav")
        self.assertAlmostEqual(result.response.confidence, 0.82)
        config = processor.client.models.calls[0]["config"]
        # Gemini 3+ answers response_logprobs with a 400 and ignores temperature.
        self.assertIsNone(config.response_logprobs)
        self.assertIsNone(config.temperature)
        self.assertIn("confidence", config.response_schema["properties"])
        self.assertEqual(result.metrics["input_tokens"], 1000)
        # 1000/1e6*1.0 + 500/1e6*2.0
        self.assertAlmostEqual(result.metrics["estimated_cost_usd"], 0.002)

    def test_a_missing_or_odd_confidence_never_breaks_the_result(self) -> None:
        for raw, expected in ((None, 0.0), ("high", 0.0), (1.7, 1.0), (-0.3, 0.0), ("0.4", 0.4)):
            payload = {"translation": "x"} if raw is None else {"translation": "x", "confidence": raw}
            processor = self._processor(self._response(payload))
            result = processor.process(b"RIFF", "vi", "session-1", 1, "req-1")
            self.assertAlmostEqual(result.response.confidence, expected, msg=repr(raw))


if __name__ == "__main__":
    unittest.main()
