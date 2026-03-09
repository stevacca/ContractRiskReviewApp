"""
Available LLM models and their provider configurations.

Providers currently supported:
  - anthropic  → Claude models via Anthropic SDK  (requires ANTHROPIC_API_KEY)
  - ollama     → Local models via Ollama           (requires Ollama running locally)

Adding a new provider:
  1. Add ModelInfo entries below with the correct provider/base_url/api_key_env.
  2. If it's OpenAI-compatible (Ollama, Groq, LM Studio…) it works out of the box
     via providers/openai_compat.py — no new code needed.
  3. For entirely different SDKs, implement a new class in providers/ and register
     it in providers/__init__.py.
"""

from dataclasses import dataclass
from typing import Any


@dataclass
class ModelInfo:
    id: str                          # App-internal key (used in form fields, URLs, saved analyses)
    name: str                        # Display name shown in the UI
    description: str                 # Shown as tooltip / model card description
    provider: str                    # "anthropic" | "openai" | "ollama" | "groq" | ...
    supports_thinking: bool = False   # Adaptive thinking (Anthropic Opus only)
    supports_reasoning: bool = False  # Model has explicit reasoning capabilities (GPT-5, o-series)
    reasoning_effort: str = ""        # "low" | "medium" | "high" — sent to API when non-empty
    is_o_series: bool = False         # True for o-series models: forces developer role + max_completion_tokens
    api_model_id: str = ""           # Actual model ID sent to the provider API (defaults to id)
    base_url: str | None = None      # Custom API base URL (Ollama, LM Studio, etc.)
    api_key_env: str | None = None        # Name of the env var holding the API key (None = no key needed)
    max_output_tokens: int | None = None  # Max output tokens; None = use the API/model default (no limit imposed)

    def __post_init__(self):
        # If api_model_id is not explicitly set, fall back to id
        if not self.api_model_id:
            self.api_model_id = self.id

    def thinking_config(self) -> dict[str, Any] | None:
        """Returns the Anthropic thinking parameter dict, or None."""
        if self.supports_thinking:
            return {"type": "adaptive"}
        return None


# ---------------------------------------------------------------------------
# Model registry
# ---------------------------------------------------------------------------

AVAILABLE_MODELS: dict[str, ModelInfo] = {

    # ── Anthropic ────────────────────────────────────────────────────────────
    "claude-opus-4-6": ModelInfo(
        id="claude-opus-4-6",
        name="Claude Opus 4.6",
        provider="anthropic",
        api_key_env="ANTHROPIC_API_KEY",
        description=(
            "Modello più potente. Ragionamento adattivo approfondito. "
            "Consigliato per analisi legali complesse. Più lento e costoso."
        ),
        supports_thinking=True,
        max_output_tokens=32_768,
    ),
    "claude-sonnet-4-6": ModelInfo(
        id="claude-sonnet-4-6",
        name="Claude Sonnet 4.6",
        provider="anthropic",
        api_key_env="ANTHROPIC_API_KEY",
        description=(
            "Ottimo bilanciamento tra qualità e velocità. "
            "Consigliato per uso quotidiano e volumi moderati."
        ),
        supports_thinking=False,
        max_output_tokens=32_768,
    ),
    "claude-haiku-4-5": ModelInfo(
        id="claude-haiku-4-5",
        name="Claude Haiku 4.5",
        provider="anthropic",
        api_key_env="ANTHROPIC_API_KEY",
        description=(
            "Veloce ed economico. Adatto per analisi essenziali, "
            "prototipi o elaborazione di grandi volumi di contratti."
        ),
        supports_thinking=False,
        max_output_tokens=32_768,
    ),

    # ── OpenAI ───────────────────────────────────────────────────────────────
    # Requires OPENAI_API_KEY in the environment.
    "gpt-5-2025-08-07": ModelInfo(
        id="gpt-5-2025-08-07",
        name="GPT-5",
        provider="openai",
        api_key_env="OPENAI_API_KEY",
        description=(
            "Modello flagship di OpenAI con reasoning integrato. "
            "Output strutturato nativo via JSON schema. "
            "Alta qualità per analisi legali complesse."
        ),
        supports_reasoning=True,
        reasoning_effort="medium",   # passa reasoning_effort all'API (opzionale per GPT-5)
        is_o_series=False,           # usa system role (non o-series)
        max_output_tokens=None,      # nessun limite imposto — usa il massimo del modello
    ),
    "o4-mini": ModelInfo(
        id="o4-mini",
        name="OpenAI o4-mini (Reasoning)",
        provider="openai",
        api_key_env="OPENAI_API_KEY",
        description=(
            "Modello o-series di OpenAI. Ragionamento interno approfondito "
            "prima di produrre l'output. Eccellente per analisi strutturate complesse."
        ),
        supports_reasoning=True,
        reasoning_effort="medium",
        is_o_series=True,            # developer role + max_completion_tokens
        max_output_tokens=None,      # nessun limite imposto — usa il massimo del modello
    ),

    # ── Ollama (local) ───────────────────────────────────────────────────────
    # These models run entirely on your machine: no API cost, full privacy.
    # Prerequisites: install Ollama (https://ollama.com) and pull each model.
    "ollama/llama3.2": ModelInfo(
        id="ollama/llama3.2",
        api_model_id="llama3.2",
        name="LLaMA 3.2 (3B)",
        provider="ollama",
        api_key_env=None,
        base_url="http://localhost:11434/v1",
        description=(
            "Modello locale leggero e veloce. Gratuito, nessun dato inviato in rete. "
            "Installa con: ollama pull llama3.2"
        ),
        max_output_tokens=8_192,
    ),
    "ollama/qwen2.5": ModelInfo(
        id="ollama/qwen2.5",
        api_model_id="qwen2.5:latest",
        name="Qwen 2.5 (7B)",
        provider="ollama",
        api_key_env=None,
        base_url="http://localhost:11434/v1",
        description=(
            "Ottimo per testi italiani e analisi legali. Gratuito, nessun dato inviato in rete. "
            "Installa con: ollama pull qwen2.5"
        ),
        max_output_tokens=8_192,
    ),
    "ollama/mistral": ModelInfo(
        id="ollama/mistral",
        api_model_id="mistral",
        name="Mistral 7B",
        provider="ollama",
        api_key_env=None,
        base_url="http://localhost:11434/v1",
        description=(
            "Modello bilanciato con buone prestazioni su testi legali. "
            "Installa con: ollama pull mistral"
        ),
        max_output_tokens=8_192,
    ),
}

DEFAULT_MODEL_ID = "claude-haiku-4-5"

# ---------------------------------------------------------------------------
# Accessors
# ---------------------------------------------------------------------------

def get_model(model_id: str) -> ModelInfo | None:
    return AVAILABLE_MODELS.get(model_id)


def list_models() -> list[dict]:
    """Serialize all models for the GET /models endpoint."""
    return [
        {
            "id": m.id,
            "name": m.name,
            "description": m.description,
            "provider": m.provider,
            "supports_thinking": m.supports_thinking,
            "supports_reasoning": m.supports_reasoning,
            "is_o_series": m.is_o_series,
            "base_url": m.base_url,
        }
        for m in AVAILABLE_MODELS.values()
    ]
