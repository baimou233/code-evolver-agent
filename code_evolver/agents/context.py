"""Context Agent - builds long-term context memory for informed refactoring."""

from dataclasses import dataclass, field
from typing import List, Optional

from code_evolver.agents.base import BaseAgent, AgentResponse
from code_evolver.agents.planning import Task
from code_evolver.index.vector_store import VectorStore
from code_evolver.index.summarizer import SummaryCache
from code_evolver.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ContextResult:
    """Gathered context for a task."""
    related_code: List[str] = field(default_factory=list)
    historical_prs: List[str] = field(default_factory=list)
    conventions: List[str] = field(default_factory=list)
    similar_modules: List[str] = field(default_factory=list)
    summary: str = ""
    token_usage: int = 0


class ContextAgent(BaseAgent):
    """Gathers relevant context from vector index, git history, and conventions."""

    def __init__(self, config, vector_store: VectorStore = None, summary_cache: SummaryCache = None):
        super().__init__(config)
        self.vector_store = vector_store or VectorStore(config)
        self.summary_cache = summary_cache or SummaryCache(config)

    def _build_system_prompt(self) -> str:
        return """You are the Context Agent in a code evolution system.
Your role is to gather and synthesize relevant context for a given task.

Given a task description and search results, produce a concise context summary that includes:
1. Relevant code snippets and their purpose
2. Historical patterns from similar PRs
3. Applicable coding conventions
4. Related modules and their dependencies

Output a structured summary that will help the Refactor Agent make informed decisions.
Be concise but comprehensive. Focus on information that affects the refactoring strategy."""

    def gather(self, repo_path: str, task: Task) -> ContextResult:
        """Gather all relevant context for a task."""
        result = ContextResult()

        # Search vector index for related code
        query = f"{task.title} {task.description} {' '.join(task.affected_files)}"
        results = self.vector_store.search(query, top_k=10)
        result.related_code = [r.content for r in results]

        # Check summary cache for affected files
        for file_path in task.affected_files:
            cached = self.summary_cache.get(file_path)
            if cached:
                result.related_code.append(f"[Summary] {file_path}: {cached}")

        # Build context prompt for LLM synthesis
        context_parts = []
        for i, code in enumerate(result.related_code[:5]):
            context_parts.append(f"### Related Code {i + 1}:\n```\n{code[:2000]}\n```")

        prompt = f"""Task: {task.title}
Description: {task.description}
Affected files: {', '.join(task.affected_files)}

Synthesize the gathered context into a concise summary for the Refactor Agent."""

        context = "\n\n".join(context_parts)
        response = self._think(prompt, context)
        result.summary = response.content
        result.token_usage = response.token_usage
        return result
