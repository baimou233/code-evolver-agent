"""Validation Agent - verifies refactoring proposals are safe to merge."""

import subprocess
from dataclasses import dataclass, field
from typing import List

from code_evolver.agents.base import BaseAgent, AgentResponse
from code_evolver.agents.refactor import RefactorProposal
from code_evolver.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ValidationIssue:
    """A single validation issue."""
    check: str  # test | lint | type_check | dependency | regression
    severity: str  # error | warning
    message: str
    file: str = ""


@dataclass
class ValidationResult:
    """Result of validating a refactoring proposal."""
    passed: bool = False
    summary: str = ""
    issues: List[ValidationIssue] = field(default_factory=list)
    checks_run: List[str] = field(default_factory=list)


class ValidationAgent(BaseAgent):
    """Validates refactoring proposals through multiple verification steps."""

    def _build_system_prompt(self) -> str:
        return """You are the Validation Agent in a code evolution system.
Your role is to analyze validation results and determine if a refactoring proposal is safe to merge.

Given test results, lint output, type check results, and dependency analysis,
provide a final assessment:
- PASS: All checks passed, safe to merge
- FAIL: Critical issues found, must fix before merging
- WARN: Minor issues found, review recommended

Output JSON:
{
  "verdict": "PASS|FAIL|WARN",
  "summary": "Brief explanation",
  "critical_issues": ["list of must-fix items"],
  "recommendations": ["list of suggestions"]
}"""

    def validate(self, repo_path: str, proposal: RefactorProposal) -> ValidationResult:
        """Run all validation checks on a proposal."""
        result = ValidationResult()
        issues = []

        # Run checks based on config
        if self.config.agents.run_tests:
            test_result = self._run_tests(repo_path)
            issues.extend(test_result)
            result.checks_run.append("tests")

        if self.config.agents.run_lint:
            lint_result = self._run_lint(repo_path)
            issues.extend(lint_result)
            result.checks_run.append("lint")

        if self.config.agents.run_type_check:
            type_result = self._run_type_check(repo_path)
            issues.extend(type_result)
            result.checks_run.append("type_check")

        dep_result = self._check_dependencies(repo_path)
        issues.extend(dep_result)
        result.checks_run.append("dependencies")

        result.issues = issues
        result.passed = not any(i.severity == "error" for i in issues)
        result.summary = self._build_summary(issues)
        return result

    def _run_tests(self, repo_path: str) -> List[ValidationIssue]:
        """Run unit tests."""
        issues = []
        try:
            proc = subprocess.run(
                ["python", "-m", "pytest", "--tb=short", "-q"],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=self.config.agents.timeout_seconds,
            )
            if proc.returncode != 0:
                issues.append(ValidationIssue(
                    check="test",
                    severity="error",
                    message=f"Tests failed:\n{proc.stdout[-1000:]}",
                ))
        except FileNotFoundError:
            logger.info("pytest not found, skipping test check")
        except subprocess.TimeoutExpired:
            issues.append(ValidationIssue(
                check="test",
                severity="error",
                message="Test execution timed out",
            ))
        return issues

    def _run_lint(self, repo_path: str) -> List[ValidationIssue]:
        """Run linter (ruff or flake8)."""
        issues = []
        for cmd in [["ruff", "check", "."], ["flake8", "."]]:
            try:
                proc = subprocess.run(
                    cmd,
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
                if proc.returncode != 0:
                    issues.append(ValidationIssue(
                        check="lint",
                        severity="warning",
                        message=f"Lint issues:\n{proc.stdout[-500:]}",
                    ))
                break
            except FileNotFoundError:
                continue
        return issues

    def _run_type_check(self, repo_path: str) -> List[ValidationIssue]:
        """Run type checker (mypy)."""
        issues = []
        try:
            proc = subprocess.run(
                ["mypy", "--ignore-missing-imports", "."],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=120,
            )
            if proc.returncode != 0:
                issues.append(ValidationIssue(
                    check="type_check",
                    severity="warning",
                    message=f"Type check issues:\n{proc.stdout[-500:]}",
                ))
        except FileNotFoundError:
            logger.info("mypy not found, skipping type check")
        return issues

    def _check_dependencies(self, repo_path: str) -> List[ValidationIssue]:
        """Check for dependency conflicts."""
        issues = []
        try:
            proc = subprocess.run(
                ["pip", "check"],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=30,
            )
            if proc.returncode != 0:
                issues.append(ValidationIssue(
                    check="dependency",
                    severity="warning",
                    message=f"Dependency issues:\n{proc.stdout[-300:]}",
                ))
        except FileNotFoundError:
            pass
        return issues

    def _build_summary(self, issues: List[ValidationIssue]) -> str:
        """Build a human-readable summary."""
        if not issues:
            return "All checks passed"
        errors = sum(1 for i in issues if i.severity == "error")
        warnings = sum(1 for i in issues if i.severity == "warning")
        return f"{errors} error(s), {warnings} warning(s)"
