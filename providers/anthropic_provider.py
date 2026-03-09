"""
Anthropic provider — uses the official Anthropic SDK with native structured output.

Features:
  - Strict JSON schema enforcement via output_config
  - Adaptive thinking support for Opus models
  - stream() + get_final_message() to avoid HTTP timeouts on large outputs
"""

import os

from fastapi import HTTPException

from .base import AnalysisResult, LLMProvider


# ---------------------------------------------------------------------------
# Helpers (Anthropic-specific)
# ---------------------------------------------------------------------------

def get_anthropic_client():
    try:
        import anthropic as _anthropic
    except ImportError as exc:
        raise HTTPException(
            status_code=500,
            detail="Libreria 'anthropic' non installata. Esegui: pip install anthropic",
        ) from exc

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail=(
                "ANTHROPIC_API_KEY non configurata. "
                "Imposta la variabile d'ambiente nel file .env per usare i modelli Anthropic."
            ),
        )
    return _anthropic.Anthropic(api_key=api_key)


def _make_strict_json_schema(schema: dict) -> dict:
    """
    Recursively adds `additionalProperties: false` to every object in the JSON Schema.
    Required by the Claude API for guaranteed structured outputs.
    """
    schema = dict(schema)

    if schema.get("type") == "object" and "properties" in schema:
        schema["additionalProperties"] = False
        schema["properties"] = {
            k: _make_strict_json_schema(v)
            for k, v in schema["properties"].items()
        }

    for compound_key in ("anyOf", "oneOf", "allOf"):
        if compound_key in schema:
            schema[compound_key] = [
                _make_strict_json_schema(s) for s in schema[compound_key]
            ]

    if "items" in schema:
        schema["items"] = _make_strict_json_schema(schema["items"])

    if "$defs" in schema:
        schema["$defs"] = {
            k: _make_strict_json_schema(v)
            for k, v in schema["$defs"].items()
        }

    return schema


# ---------------------------------------------------------------------------
# Provider
# ---------------------------------------------------------------------------

class AnthropicProvider(LLMProvider):
    def run_analysis(self, document_text: str, skill, model) -> AnalysisResult:
        client = get_anthropic_client()
        strict_schema = _make_strict_json_schema(skill.output_model.model_json_schema())

        # Anthropic SDK requires max_tokens to be set explicitly.
        # Use the configured value or fall back to 32_768 (safe maximum for all Claude models).
        _max_tokens = model.max_output_tokens if model.max_output_tokens is not None else 32_768

        stream_kwargs: dict = dict(
            model=model.api_model_id,
            max_tokens=_max_tokens,
            system=skill.system_prompt,
            messages=[
                {
                    "role": "user",
                    "content": (
                        f"Analizza il seguente contratto:\n\n"
                        f"---\n{document_text}\n---"
                    ),
                }
            ],
            output_config={"format": {"type": "json_schema", "schema": strict_schema}},
        )

        thinking = model.thinking_config()
        if thinking:
            stream_kwargs["thinking"] = thinking

        try:
            import anthropic as _anthropic
            # stream() + get_final_message() avoids HTTP timeouts on large outputs
            with client.messages.stream(**stream_kwargs) as stream:
                final_message = stream.get_final_message()
        except _anthropic.BadRequestError as exc:
            raise HTTPException(
                status_code=400,
                detail=f"Errore nella richiesta a Claude: {exc.message}",
            ) from exc

        text_block = next(
            (b for b in final_message.content if b.type == "text"), None
        )
        if text_block is None:
            raise HTTPException(
                status_code=500,
                detail="Claude non ha prodotto output testuale. Riprova.",
            )

        try:
            parsed = skill.output_model.model_validate_json(text_block.text)
        except Exception as exc:
            raise HTTPException(
                status_code=500,
                detail=f"L'output di Claude non corrisponde allo schema atteso: {exc}",
            ) from exc

        return AnalysisResult(
            parsed=parsed,
            usage={
                "input_tokens": final_message.usage.input_tokens,
                "output_tokens": final_message.usage.output_tokens,
            },
        )
