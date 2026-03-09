"""
Abstract base class for LLM providers.

Each provider implements run_analysis() and returns an AnalysisResult.
The rest of the application (endpoints, skills, output_models) is provider-agnostic.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from pydantic import BaseModel as PydanticModel


@dataclass
class AnalysisResult:
    parsed: PydanticModel
    usage: dict  # {"input_tokens": int, "output_tokens": int}


class LLMProvider(ABC):
    @abstractmethod
    def run_analysis(self, document_text: str, skill, model) -> AnalysisResult:
        """
        Run a legal analysis on the given document text.

        Args:
            document_text: Pre-parsed contract text.
            skill:         LegalSkill instance with system_prompt and output_model.
            model:         ModelInfo instance with provider config and max_output_tokens.

        Returns:
            AnalysisResult with parsed Pydantic model + token usage.

        Raises:
            HTTPException on API / parsing errors.
        """
        ...
