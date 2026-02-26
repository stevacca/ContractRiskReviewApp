"""
Available Claude models and their capabilities.

Thinking support:
  - claude-opus-4-6  → adaptive thinking (ragionamento profondo, raccomandato per analisi legale)
  - claude-sonnet-4-6 → nessun thinking (buona qualità, più veloce)
  - claude-haiku-4-5  → nessun thinking (veloce ed economico)

Structured outputs (client.messages.parse) sono supportati da tutti e tre i modelli.
"""

from dataclasses import dataclass
from typing import Any


@dataclass
class ModelInfo:
    id: str
    name: str
    description: str
    supports_thinking: bool  # se True, usa thinking: {"type": "adaptive"}

    def thinking_config(self) -> dict[str, Any] | None:
        """Restituisce il parametro thinking da passare alla chiamata API, oppure None."""
        if self.supports_thinking:
            return {"type": "adaptive"}
        return None


AVAILABLE_MODELS: dict[str, ModelInfo] = {
    "claude-opus-4-6": ModelInfo(
        id="claude-opus-4-6",
        name="Claude Opus 4.6",
        description=(
            "Modello più potente. Ragionamento adattivo approfondito. "
            "Consigliato per analisi legali complesse. Più lento e costoso."
        ),
        supports_thinking=True,
    ),
    "claude-sonnet-4-6": ModelInfo(
        id="claude-sonnet-4-6",
        name="Claude Sonnet 4.6",
        description=(
            "Ottimo bilanciamento tra qualità e velocità. "
            "Consigliato per uso quotidiano e volumi moderati."
        ),
        supports_thinking=False,
    ),
    "claude-haiku-4-5": ModelInfo(
        id="claude-haiku-4-5",
        name="Claude Haiku 4.5",
        description=(
            "Veloce ed economico. Adatto per analisi essenziali, "
            "prototipi o elaborazione di grandi volumi di contratti."
        ),
        supports_thinking=False,
    ),
}

DEFAULT_MODEL_ID = "claude-opus-4-6"


def get_model(model_id: str) -> ModelInfo | None:
    return AVAILABLE_MODELS.get(model_id)


def list_models() -> list[dict]:
    return [
        {
            "id": m.id,
            "name": m.name,
            "description": m.description,
            "supports_thinking": m.supports_thinking,
        }
        for m in AVAILABLE_MODELS.values()
    ]
