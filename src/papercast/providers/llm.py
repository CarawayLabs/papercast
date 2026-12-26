import json
from typing import Any

from openai import OpenAI

from papercast.config import Settings


class LlmProviderError(RuntimeError):
    pass


def generate_json(
    *, settings: Settings, model: str, instructions: str, input_text: str
) -> dict[str, Any]:
    if settings.llm_provider == "fake":
        raise LlmProviderError("fake provider does not generate remote content")
    if not settings.openai_api_key:
        raise LlmProviderError("PAPERCAST_OPENAI_API_KEY is required for the OpenAI provider")
    try:
        response = OpenAI(api_key=settings.openai_api_key, timeout=90).responses.create(
            model=model,
            instructions=instructions,
            input=input_text,
        )
        text = response.output_text.strip()
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end < start:
            raise ValueError("response did not contain a JSON object")
        result = json.loads(text[start : end + 1])
    except Exception as exc:
        raise LlmProviderError("LLM generation failed") from exc
    if not isinstance(result, dict):
        raise LlmProviderError("LLM response was not a JSON object")
    return result
