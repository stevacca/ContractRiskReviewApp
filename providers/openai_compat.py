"""
OpenAI-compatible provider — works with any OpenAI-compatible API endpoint.

Supported backends (non-exhaustive):
  - Ollama      → http://localhost:11434/v1  (local, free, private)
  - OpenAI      → https://api.openai.com/v1  (requires OPENAI_API_KEY)
  - Groq        → https://api.groq.com/openai/v1  (requires GROQ_API_KEY)
  - LM Studio   → http://localhost:1234/v1
  - OpenRouter  → https://openrouter.ai/api/v1

Structured output strategy:
  Unlike Anthropic (which has a native JSON schema mode), OpenAI-compatible
  providers are handled by embedding the full JSON schema inside the system prompt
  and using response_format={"type": "json_object"} for JSON enforcement.
  The response is then validated against the Pydantic output model.
"""

import json
import os

from fastapi import HTTPException

from .base import AnalysisResult, LLMProvider


def _build_schema_prompt(skill) -> str:
    """Returns the JSON schema formatted for inclusion in a system prompt."""
    schema = skill.output_model.model_json_schema()
    schema_str = json.dumps(schema, ensure_ascii=False, indent=2)
    return (
        "\n\n---\n"
        "FORMATO DI RISPOSTA OBBLIGATORIO\n"
        "Rispondi ESCLUSIVAMENTE con un oggetto JSON valido, senza nessun testo "
        "prima o dopo il JSON e senza blocchi markdown (no ```json).\n"
        "Il JSON deve rispettare esattamente questo schema:\n"
        f"{schema_str}"
    )


class OpenAICompatProvider(LLMProvider):
    def run_analysis(self, document_text: str, skill, model) -> AnalysisResult:
        try:
            import openai
        except ImportError as exc:
            raise HTTPException(
                status_code=500,
                detail=(
                    "Libreria 'openai' non installata. "
                    "Esegui: pip install openai"
                ),
            ) from exc

        # Resolve API key from environment
        api_key = "ollama"  # Ollama accepts any non-empty key
        if model.api_key_env:
            api_key = os.getenv(model.api_key_env) or api_key

        # Resolve base URL (env var override → ModelInfo value → default Ollama)
        base_url = (
            os.getenv("OLLAMA_BASE_URL", "").rstrip("/") + "/v1"
            if model.provider == "ollama" and os.getenv("OLLAMA_BASE_URL")
            else model.base_url
        )

        client = openai.OpenAI(api_key=api_key, base_url=base_url)

        enhanced_system = skill.system_prompt + _build_schema_prompt(skill)

        create_kwargs: dict = dict(
            model=model.api_model_id,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": enhanced_system},
                {
                    "role": "user",
                    "content": (
                        f"Analizza il seguente contratto:\n\n"
                        f"---\n{document_text}\n---"
                    ),
                },
            ],
        )
        if model.max_output_tokens is not None:
            create_kwargs["max_tokens"] = model.max_output_tokens

        try:
            response = client.chat.completions.create(**create_kwargs)
        except openai.APIConnectionError as exc:
            endpoint = base_url or model.base_url or "endpoint"
            raise HTTPException(
                status_code=503,
                detail=(
                    f"Impossibile connettersi a {endpoint}. "
                    f"Assicurati che il servizio sia in esecuzione. "
                    f"Per Ollama: esegui 'ollama serve' e poi 'ollama pull {model.api_model_id}'."
                ),
            ) from exc
        except openai.NotFoundError as exc:
            raise HTTPException(
                status_code=404,
                detail=(
                    f"Modello '{model.api_model_id}' non trovato. "
                    f"Per Ollama: esegui 'ollama pull {model.api_model_id}'."
                ),
            ) from exc
        except openai.AuthenticationError as exc:
            raise HTTPException(
                status_code=401,
                detail=(
                    f"Credenziali non valide per il provider '{model.provider}'. "
                    f"Controlla la variabile d'ambiente '{model.api_key_env}'."
                ),
            ) from exc
        except openai.APIStatusError as exc:
            raise HTTPException(
                status_code=exc.status_code,
                detail=f"Errore dal provider '{model.provider}': {exc.message}",
            ) from exc

        raw_text = (response.choices[0].message.content or "").strip()

        # Strip accidental markdown code fences if the model adds them anyway
        if raw_text.startswith("```"):
            lines = raw_text.splitlines()
            raw_text = "\n".join(
                line for line in lines
                if not line.strip().startswith("```")
            ).strip()

        try:
            parsed = skill.output_model.model_validate_json(raw_text)
        except Exception as exc:
            raise HTTPException(
                status_code=500,
                detail=(
                    f"L'output del modello '{model.name}' non corrisponde allo schema atteso: {exc}. "
                    "Prova un modello più capace (es. Qwen 2.5 7B o un modello Anthropic)."
                ),
            ) from exc

        usage = response.usage
        return AnalysisResult(
            parsed=parsed,
            usage={
                "input_tokens": usage.prompt_tokens if usage else 0,
                "output_tokens": usage.completion_tokens if usage else 0,
            },
        )
