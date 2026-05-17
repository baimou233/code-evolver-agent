"""Configuration loader."""

import os
from dataclasses import dataclass, field
from typing import Optional

import yaml


@dataclass
class LLMConfig:
    provider: str = "openai"
    api_key: str = ""
    model: str = "gpt-4o"
    max_tokens: int = 4096
    temperature: float = 0.2
    base_url: Optional[str] = None


@dataclass
class AgentConfig:
    max_tasks_per_run: int = 10
    risk_threshold: float = 0.7
    index_backend: str = "faiss"
    cache_ttl_hours: int = 24
    max_context_tokens: int = 128000
    strategy: str = "incremental"
    max_files_per_pr: int = 5
    chain_of_thought: bool = True
    run_tests: bool = True
    run_lint: bool = True
    run_type_check: bool = True
    timeout_seconds: int = 300


@dataclass
class GitConfig:
    auto_commit: bool = False
    branch_prefix: str = "evolver/"
    pr_auto_create: bool = True


@dataclass
class VectorConfig:
    backend: str = "faiss"
    embedding_model: str = "text-embedding-3-small"
    chunk_size: int = 512
    overlap: int = 64


@dataclass
class Config:
    llm: LLMConfig = field(default_factory=LLMConfig)
    agents: AgentConfig = field(default_factory=AgentConfig)
    git: GitConfig = field(default_factory=GitConfig)
    vector: VectorConfig = field(default_factory=VectorConfig)


def _resolve_env(value: str) -> str:
    """Resolve ${ENV_VAR} patterns in config values."""
    if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
        env_key = value[2:-1]
        return os.environ.get(env_key, "")
    return value


def load_config(path: str = "config.yaml") -> Config:
    """Load configuration from YAML file with env var resolution."""
    if not os.path.exists(path):
        return Config()

    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    llm_raw = raw.get("llm", {})
    llm = LLMConfig(
        provider=llm_raw.get("provider", "openai"),
        api_key=_resolve_env(llm_raw.get("api_key", "")),
        model=llm_raw.get("model", "gpt-4o"),
        max_tokens=llm_raw.get("max_tokens", 4096),
        temperature=llm_raw.get("temperature", 0.2),
        base_url=llm_raw.get("base_url"),
    )

    agent_raw = raw.get("agents", {})
    agents = AgentConfig(
        max_tasks_per_run=agent_raw.get("planning", {}).get("max_tasks_per_run", 10),
        risk_threshold=agent_raw.get("planning", {}).get("risk_threshold", 0.7),
        index_backend=agent_raw.get("context", {}).get("index_backend", "faiss"),
        cache_ttl_hours=agent_raw.get("context", {}).get("cache_ttl_hours", 24),
        max_context_tokens=agent_raw.get("context", {}).get("max_context_tokens", 128000),
        strategy=agent_raw.get("refactor", {}).get("strategy", "incremental"),
        max_files_per_pr=agent_raw.get("refactor", {}).get("max_files_per_pr", 5),
        chain_of_thought=agent_raw.get("refactor", {}).get("chain_of_thought", True),
        run_tests=agent_raw.get("validation", {}).get("run_tests", True),
        run_lint=agent_raw.get("validation", {}).get("run_lint", True),
        run_type_check=agent_raw.get("validation", {}).get("run_type_check", True),
        timeout_seconds=agent_raw.get("validation", {}).get("timeout_seconds", 300),
    )

    git_raw = raw.get("git", {})
    git = GitConfig(
        auto_commit=git_raw.get("auto_commit", False),
        branch_prefix=git_raw.get("branch_prefix", "evolver/"),
        pr_auto_create=git_raw.get("pr_auto_create", True),
    )

    vec_raw = raw.get("vector", {})
    vector = VectorConfig(
        backend=vec_raw.get("backend", "faiss"),
        embedding_model=vec_raw.get("embedding_model", "text-embedding-3-small"),
        chunk_size=vec_raw.get("chunk_size", 512),
        overlap=vec_raw.get("overlap", 64),
    )

    return Config(llm=llm, agents=agents, git=git, vector=vector)
