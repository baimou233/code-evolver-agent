"""Refactor Agent - generates refactoring proposals using Chain-of-Thought reasoning."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from code_evolver.agents.base import BaseAgent, AgentResponse
from code_evolver.agents.planning import Task
from code_evolver.agents.context import ContextResult
from code_evolver.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class FileChange:
    """A proposed change to a single file."""
    path: str
    original: str
    modified: str
    explanation: str


@dataclass
class RefactorProposal:
    """A complete refactoring proposal."""
    task_id: str
    title: str
    reasoning: str  # Chain-of-Thought reasoning
    changes: List[FileChange] = field(default_factory=list)
    token_usage: int = 0
    risk_assessment: str = ""


class RefactorAgent(BaseAgent):
    """Generates refactoring proposals with Chain-of-Thought reasoning."""

    def _build_system_prompt(self) -> str:
        return """You are the Refactor Agent in a code evolution system.
Your role is to generate safe, incremental refactoring proposals.

For each proposal, you must:
1. Think step-by-step through the problem (Chain-of-Thought)
2. Identify the root cause of the issue
3. Propose minimal, focused changes
4. Consider side effects and edge cases
5. Assess risk level

Output format (JSON):
{
  "title": "Proposal title",
  "reasoning": "Step-by-step reasoning...",
  "changes": [
    {
      "path": "file/path.py",
      "original": "original code snippet",
      "modified": "proposed replacement",
      "explanation": "Why this change is needed"
    }
  ],
  "risk_assessment": "Low/Medium/High with justification"
}

Rules:
- Prefer small, focused changes over large rewrites
- Preserve existing behavior unless explicitly fixing a bug
- Add type hints where missing
- Extract duplicated logic into shared utilities
- Maintain backward compatibility
- Output valid JSON only"""

    def propose(
        self,
        repo_path: str,
        task: Task,
        context: ContextResult,
    ) -> Optional[RefactorProposal]:
        """Generate a refactoring proposal for a task."""
        prompt = f"""## Task
Title: {task.title}
Category: {task.category}
Risk Level: {task.risk_level}
Affected Files: {', '.join(task.affected_files)}

## Description
{task.description}

## Context
{context.summary}

Generate a refactoring proposal with Chain-of-Thought reasoning."""

        response = self._think(prompt)
        proposal = self._parse_proposal(task.id, response.content)
        if proposal:
            proposal.token_usage = response.token_usage
        return proposal

    def _parse_proposal(self, task_id: str, content: str) -> Optional[RefactorProposal]:
        """Parse LLM output into a RefactorProposal."""
        import json
        import re

        match = re.search(r'\{.*\}', content, re.DOTALL)
        if not match:
            logger.warning("No JSON object found in Refactor Agent response")
            return None

        try:
            data = json.loads(match.group())
        except json.JSONDecodeError:
            logger.warning("Failed to parse Refactor Agent response as JSON")
            return None

        changes = []
        for c in data.get("changes", []):
            changes.append(FileChange(
                path=c.get("path", ""),
                original=c.get("original", ""),
                modified=c.get("modified", ""),
                explanation=c.get("explanation", ""),
            ))

        return RefactorProposal(
            task_id=task_id,
            title=data.get("title", ""),
            reasoning=data.get("reasoning", ""),
            changes=changes,
            risk_assessment=data.get("risk_assessment", ""),
        )
