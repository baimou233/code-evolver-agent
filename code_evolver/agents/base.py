"""Base Agent class with shared LLM interaction logic."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Optional

from code_evolver.config import Config
from code_evolver.utils.llm_client import LLMClient
from code_evolver.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class AgentResponse:
    """Standard response from an agent."""
    content: str
    token_usage: int = 0
    metadata: dict = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class BaseAgent(ABC):
    """Base class for all agents in the system."""

    def __init__(self, config: Config):
        self.config = config
        self.llm = LLMClient(config.llm)
        self._system_prompt = self._build_system_prompt()

    @abstractmethod
    def _build_system_prompt(self) -> str:
        """Build the system prompt specific to this agent."""
        ...

    def _think(self, prompt: str, context: str = "") -> AgentResponse:
        """Send a prompt to the LLM and get a response with CoT reasoning."""
        messages = [{"role": "system", "content": self._system_prompt}]

        if context:
            messages.append({"role": "user", "content": f"Context:\n{context}"})

        messages.append({"role": "user", "content": prompt})

        response = self.llm.chat(messages)
        return AgentResponse(
            content=response.content,
            token_usage=response.usage,
            metadata=response.metadata,
        )
