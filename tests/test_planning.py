"""Tests for Planning Agent."""

import pytest
from code_evolver.agents.planning import Task, PlanningAgent
from code_evolver.analysis.code_health import HealthReport, HealthIssue
from code_evolver.analysis.git_history import GitContext, CommitInfo
from code_evolver.config import Config


def test_task_priority_sorting():
    """Tasks should be sorted by priority (desc) then risk (asc)."""
    tasks = [
        Task(id="1", title="Low", description="", category="refactor", risk_level=0.8, priority=1),
        Task(id="2", title="High", description="", category="debt", risk_level=0.3, priority=5),
        Task(id="3", title="Mid", description="", category="coupling", risk_level=0.5, priority=3),
    ]
    sorted_tasks = sorted(tasks, key=lambda t: (-t.priority, t.risk_level))
    assert sorted_tasks[0].id == "2"
    assert sorted_tasks[1].id == "3"
    assert sorted_tasks[2].id == "1"


def test_task_dataclass():
    """Task dataclass should initialize correctly."""
    task = Task(
        id="task-001",
        title="Extract duplicate logic",
        description="Two files share similar auth logic",
        category="refactor",
        risk_level=0.4,
        affected_files=["src/auth.py", "src/middleware.py"],
        priority=4,
    )
    assert task.id == "task-001"
    assert task.category == "refactor"
    assert len(task.affected_files) == 2
    assert 0 <= task.risk_level <= 1
