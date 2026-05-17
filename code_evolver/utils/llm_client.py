"""LLM client with support for multiple providers."""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from code_evolver.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class LLMResponse:
    """Response from an LLM call."""
    content: str
    usage: int = 0
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class LLMClient:
    """Unified LLM client supporting OpenAI-compatible APIs."""

    def __init__(self, llm_config):
        self.config = llm_config
        self._client = None

    def _get_client(self):
        """Lazy-initialize the LLM client."""
        if self._client is not None:
            return self._client

        if self.config.provider in ("openai", "custom"):
            import openai
            kwargs = {"api_key": self.config.api_key}
            if self.config.base_url:
                kwargs["base_url"] = self.config.base_url
            self._client = openai.OpenAI(**kwargs)
        elif self.config.provider == "anthropic":
            import anthropic
            self._client = anthropic.Anthropic(api_key=self.config.api_key)
        else:
            raise ValueError(f"Unsupported LLM provider: {self.config.provider}")

        return self._client

    def chat(self, messages: List[Dict[str, str]]) -> LLMResponse:
        """Send a chat completion request."""
        client = self._get_client()

        try:
            if self.config.provider == "anthropic":
                return self._chat_anthropic(client, messages)
            else:
                return self._chat_openai(client, messages)
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            return LLMResponse(content=f"Error: {e}", usage=0)

    def _chat_openai(self, client, messages: List[Dict[str, str]]) -> LLMResponse:
        """Chat via OpenAI-compatible API."""
        response = client.chat.completions.create(
            model=self.config.model,
            messages=messages,
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature,
        )

        content = response.choices[0].message.content or ""
        usage = response.usage.total_tokens if response.usage else 0

        return LLMResponse(
            content=content,
            usage=usage,
            metadata={"model": response.model},
        )

    def _chat_anthropic(self, client, messages: List[Dict[str, str]]) -> LLMResponse:
        """Chat via Anthropic API."""
        # Extract system message
        system = ""
        chat_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system = msg["content"]
            else:
                chat_messages.append(msg)

        response = client.messages.create(
            model=self.config.model,
            system=system,
            messages=chat_messages,
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature,
        )

        content = response.content[0].text if response.content else ""
        usage = (response.usage.input_tokens + response.usage.output_tokens) if response.usage else 0

        return LLMResponse(
            content=content,
            usage=usage,
            metadata={"model": response.model},
        )
