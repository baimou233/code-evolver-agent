"""Orchestrator - coordinates all agents in the code evolution pipeline."""

import time
from dataclasses import dataclass, field
from typing import Optional

from rich.console import Console

from code_evolver.config import Config
from code_evolver.agents.planning import PlanningAgent
from code_evolver.agents.context import ContextAgent
from code_evolver.agents.refactor import RefactorAgent
from code_evolver.agents.validation import ValidationAgent
from code_evolver.index.vector_store import VectorStore
from code_evolver.index.summarizer import SummaryCache
from code_evolver.analysis.git_history import GitAnalyzer
from code_evolver.analysis.code_health import CodeHealthAnalyzer
from code_evolver.output.pr_generator import PRGenerator
from code_evolver.output.report import ReportGenerator
from code_evolver.utils.logger import get_logger

logger = get_logger(__name__)
console = Console()


@dataclass
class RunResult:
    tasks_count: int = 0
    issues_count: int = 0
    prs_count: int = 0
    token_usage: int = 0
    duration_seconds: float = 0.0


@dataclass
class AnalysisResult:
    health_score: float = 0.0
    issues_count: int = 0
    issues: list = field(default_factory=list)
    metrics: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "health_score": self.health_score,
            "issues_count": self.issues_count,
            "issues": self.issues,
            "metrics": self.metrics,
        }


@dataclass
class IndexStats:
    files_indexed: int = 0
    chunks_created: int = 0


class Orchestrator:
    """Coordinates Planning, Context, Refactor, and Validation agents."""

    def __init__(self, config: Config):
        self.config = config
        self.planning = PlanningAgent(config)
        self.context = ContextAgent(config)
        self.refactor = RefactorAgent(config)
        self.validation = ValidationAgent(config)
        self.vector_store = VectorStore(config)
        self.summary_cache = SummaryCache(config)
        self.git_analyzer = GitAnalyzer(config)
        self.health_analyzer = CodeHealthAnalyzer(config)
        self.pr_generator = PRGenerator(config)
        self.report_generator = ReportGenerator(config)
        self._total_tokens = 0

    def run(self, repo_path: str, dry_run: bool = False) -> RunResult:
        """Run the full pipeline: plan → context → refactor → validate."""
        start = time.time()
        result = RunResult()

        # Step 1: Build / update vector index
        console.print("[bold]1/5[/] Building vector index...")
        self.vector_store.build(repo_path)

        # Step 2: Planning Agent - decompose tasks
        console.print("[bold]2/5[/] Planning Agent: analyzing repo structure...")
        git_context = self.git_analyzer.get_recent_changes(repo_path)
        health = self.health_analyzer.analyze(repo_path)
        tasks = self.planning.decompose(repo_path, git_context, health)
        result.tasks_count = len(tasks)
        console.print(f"  Generated [cyan]{len(tasks)}[/] tasks")

        # Step 3: For each task, Context → Refactor → Validate
        prs_created = 0
        all_issues = []

        for i, task in enumerate(tasks):
            console.print(f"\n[bold]3/5[/] Processing task [{i + 1}/{len(tasks)}]: {task.title}")

            # Context Agent: gather relevant context
            ctx = self.context.gather(repo_path, task)

            # Refactor Agent: generate fix
            proposal = self.refactor.propose(repo_path, task, ctx)
            if proposal is None:
                console.print(f"  [dim]Skipped (no actionable fix)[/]")
                continue

            # Validation Agent: verify the fix
            validation = self.validation.validate(repo_path, proposal)

            if not validation.passed:
                console.print(f"  [red]Validation failed:[/] {validation.summary}")
                all_issues.extend(validation.issues)
                continue

            console.print(f"  [green]Validation passed[/]")

            # Create PR if not dry-run
            if not dry_run and self.config.git.pr_auto_create:
                pr = self.pr_generator.create(repo_path, task, proposal)
                if pr:
                    prs_created += 1
                    console.print(f"  [green]PR created:[/] {pr.title}")

            self._total_tokens += ctx.token_usage + proposal.token_usage

        result.issues_count = len(all_issues)
        result.prs_count = prs_created
        result.token_usage = self._total_tokens
        result.duration_seconds = time.time() - start
        return result

    def analyze(self, repo_path: str) -> AnalysisResult:
        """Analyze repository health without making changes."""
        self.vector_store.build(repo_path)
        health = self.health_analyzer.analyze(repo_path)
        issues = self.health_analyzer.get_issues(repo_path)

        return AnalysisResult(
            health_score=health.score,
            issues_count=len(issues),
            issues=[i.to_dict() for i in issues],
            metrics=health.metrics,
        )

    def build_index(self, repo_path: str) -> IndexStats:
        """Build vector index for a repository."""
        stats = self.vector_store.build(repo_path)
        return IndexStats(
            files_indexed=stats.get("files", 0),
            chunks_created=stats.get("chunks", 0),
        )
