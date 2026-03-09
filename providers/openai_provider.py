"""
Native OpenAI provider — uses openai.beta.chat.completions.parse() for structured output.

Supports two classes of OpenAI models:

  Standard (GPT-5, GPT-4o…)
    - system role for the skill prompt
    - max_completion_tokens parameter  ← required by all modern OpenAI models
    - reasoning_effort parameter (optional, if configured on the ModelInfo)
    - response_format = Pydantic model (native structured output)

  o-series reasoning (o3, o4-mini…)
    - developer role for the skill prompt (system role not supported)
    - max_completion_tokens parameter
    - reasoning_effort parameter (low | medium | high)
    - response_format = Pydantic model (native structured output)

Note: max_tokens is NOT used — OpenAI has deprecated it in favour of max_completion_tokens
for all models from GPT-5 and o-series onwards.
"""

import os

from fastapi import HTTPException

from .base import AnalysisResult, LLMProvider

class OpenAIProvider(LLMProvider):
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

        api_key = os.getenv(model.api_key_env or "OPENAI_API_KEY")
        if not api_key:
            raise HTTPException(
                status_code=401,
                detail=(
                    f"Chiave API OpenAI non trovata. "
                    f"Imposta la variabile d'ambiente '{model.api_key_env or 'OPENAI_API_KEY'}'."
                ),
            )

        client = openai.OpenAI(api_key=api_key)

        # o-series models (o3, o4-mini…) require the "developer" role instead of "system"
        # and use max_completion_tokens instead of max_tokens.
        is_o_series = getattr(model, "is_o_series", False)
        system_role = "developer" if is_o_series else "system"

        messages = [
            {"role": system_role, "content": skill.system_prompt},
            {
                "role": "user",
                "content": (
                    f"Analizza il seguente contratto:\n\n"
                    f"---\n{document_text}\n---"
                ),
            },
        ]

        # Build keyword arguments — parameter names differ between model families
        parse_kwargs: dict = {
            "model": model.api_model_id,
            "messages": messages,
            "response_format": skill.output_model,  # Pydantic class → native JSON schema
        }

        # Pass max_completion_tokens only when explicitly set; None = use the model's own maximum.
        if model.max_output_tokens is not None:
            parse_kwargs["max_completion_tokens"] = model.max_output_tokens

        # Pass reasoning_effort when explicitly configured on the model (GPT-5 and o-series both support it)
        reasoning_effort = getattr(model, "reasoning_effort", "")
        if reasoning_effort:
            parse_kwargs["reasoning_effort"] = reasoning_effort

        try:
            completion = client.beta.chat.completions.parse(**parse_kwargs)
        except openai.LengthFinishReasonError as exc:
            # Raised by parse() when max_completion_tokens is exhausted before the JSON
            # output is complete. For reasoning models this happens when internal reasoning
            # tokens consume the entire budget, leaving no room for the actual response.
            raise HTTPException(
                status_code=500,
                detail=(
                    f"Il modello '{model.name}' ha esaurito il budget di token "
                    f"({model.max_output_tokens:,} token) prima di completare l'output. "
                    f"I token di reasoning interno consumano parte del budget. "
                    f"Possibili soluzioni: ridurre 'reasoning_effort' oppure aumentare "
                    f"'max_output_tokens' per questo modello in models.py."
                ),
            ) from exc
        except openai.APIConnectionError as exc:
            raise HTTPException(
                status_code=503,
                detail=(
                    "Impossibile connettersi all'API OpenAI. "
                    "Verifica la connessione di rete e la validità della chiave API."
                ),
            ) from exc
        except openai.AuthenticationError as exc:
            raise HTTPException(
                status_code=401,
                detail=(
                    f"Credenziali OpenAI non valide. "
                    f"Controlla la variabile d'ambiente '{model.api_key_env or 'OPENAI_API_KEY'}'."
                ),
            ) from exc
        except openai.BadRequestError as exc:
            raise HTTPException(
                status_code=400,
                detail=f"Richiesta non valida all'API OpenAI: {exc.message}",
            ) from exc
        except openai.RateLimitError as exc:
            raise HTTPException(
                status_code=429,
                detail="Rate limit OpenAI superato. Riprova tra qualche istante.",
            ) from exc
        except openai.APIStatusError as exc:
            raise HTTPException(
                status_code=exc.status_code,
                detail=f"Errore dall'API OpenAI ({exc.status_code}): {exc.message}",
            ) from exc

        choice = completion.choices[0].message

        # Structured output refusal (model refused to answer)
        if choice.refusal:
            raise HTTPException(
                status_code=422,
                detail=f"Il modello ha rifiutato la richiesta: {choice.refusal}",
            )

        parsed = choice.parsed
        if parsed is None:
            raise HTTPException(
                status_code=500,
                detail=(
                    "Il modello non ha restituito un output strutturato valido. "
                    "Prova con un modello diverso o semplifica il documento."
                ),
            )

        usage = completion.usage
        return AnalysisResult(
            parsed=parsed,
            usage={
                "input_tokens": usage.prompt_tokens if usage else 0,
                "output_tokens": usage.completion_tokens if usage else 0,
            },
        )
