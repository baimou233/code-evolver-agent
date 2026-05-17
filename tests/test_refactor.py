"""Tests for Refactor Agent."""

import pytest
from code_evolver.agents.refactor import FileChange, RefactorProposal


def test_file_change():
    """FileChange should store change data."""
    change = FileChange(
        path="src/utils.py",
        original="def foo():\n    pass",
        modified="def foo() -> None:\n    pass",
        explanation="Add return type hint",
    )
    assert change.path == "src/utils.py"
    assert "-> None" in change.modified


def test_refactor_proposal():
    """RefactorProposal should aggregate changes."""
    changes = [
        FileChange("a.py", "old", "new", "fix 1"),
        FileChange("b.py", "old", "new", "fix 2"),
    ]
    proposal = RefactorProposal(
        task_id="task-001",
        title="Add type hints",
        reasoning="Step 1: Find functions. Step 2: Add hints.",
        changes=changes,
        token_usage=1200,
        risk_assessment="Low - cosmetic changes only",
    )
    assert len(proposal.changes) == 2
    assert "Low" in proposal.risk_assessment
