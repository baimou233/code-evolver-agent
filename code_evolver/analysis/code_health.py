"""Code health analysis and scoring."""

import os
from dataclasses import dataclass, field
from typing import Dict, List

from code_evolver.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class HealthIssue:
    """A single code health issue."""
    file: str
    line: int = 0
    severity: str = "info"  # info | warning | error | critical
    category: str = ""  # complexity | duplication | coupling | debt
    message: str = ""

    def to_dict(self) -> dict:
        return {
            "file": self.file,
            "line": self.line,
            "severity": self.severity,
            "category": self.category,
            "message": self.message,
        }


@dataclass
class HealthReport:
    """Overall code health report."""
    score: float = 100.0  # 0-100, higher is healthier
    issues: List[HealthIssue] = field(default_factory=list)
    metrics: Dict[str, float] = field(default_factory=dict)


class CodeHealthAnalyzer:
    """Analyzes code health across multiple dimensions."""

    def __init__(self, config):
        self.config = config

    def analyze(self, repo_path: str) -> HealthReport:
        """Run full code health analysis."""
        report = HealthReport()
        issues = []
        metrics = {}

        # Analyze each source file
        file_count = 0
        total_lines = 0
        long_files = 0
        complex_files = 0

        for root, dirs, files in os.walk(repo_path):
            dirs[:] = [d for d in dirs if d not in {
                "node_modules", ".git", "__pycache__", ".venv",
                "venv", "dist", "build", ".code_evolver",
            }]

            for filename in files:
                if not self._is_source_file(filename):
                    continue

                file_path = os.path.join(root, filename)
                rel_path = os.path.relpath(file_path, repo_path)

                try:
                    file_issues = self._analyze_file(file_path, rel_path)
                    issues.extend(file_issues)
                    file_count += 1

                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        lines = f.readlines()
                        total_lines += len(lines)
                        if len(lines) > 500:
                            long_files += 1
                except Exception as e:
                    logger.debug(f"Skipping {rel_path}: {e}")

        # Calculate metrics
        metrics["total_files"] = file_count
        metrics["total_lines"] = total_lines
        metrics["long_files"] = long_files
        metrics["issues_total"] = len(issues)
        metrics["issues_critical"] = sum(1 for i in issues if i.severity == "critical")
        metrics["issues_warning"] = sum(1 for i in issues if i.severity == "warning")

        # Calculate health score
        score = 100.0
        for issue in issues:
            if issue.severity == "critical":
                score -= 5
            elif issue.severity == "warning":
                score -= 2
            elif issue.severity == "error":
                score -= 3

        report.score = max(0, min(100, score))
        report.issues = issues
        report.metrics = metrics
        return report

    def get_issues(self, repo_path: str) -> List[HealthIssue]:
        """Get all health issues for a repository."""
        return self.analyze(repo_path).issues

    def _analyze_file(self, file_path: str, rel_path: str) -> List[HealthIssue]:
        """Analyze a single file for health issues."""
        issues = []

        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()

        # Check file length
        if len(lines) > 500:
            issues.append(HealthIssue(
                file=rel_path,
                severity="warning",
                category="complexity",
                message=f"File has {len(lines)} lines (>500). Consider splitting.",
            ))

        # Check for long functions (simple heuristic)
        func_start = None
        func_indent = 0
        for i, line in enumerate(lines):
            stripped = line.lstrip()
            if stripped.startswith(("def ", "function ", "func ")):
                if func_start is not None and i - func_start > 100:
                    issues.append(HealthIssue(
                        file=rel_path,
                        line=func_start + 1,
                        severity="warning",
                        category="complexity",
                        message=f"Function at line {func_start + 1} is {i - func_start} lines long.",
                    ))
                func_start = i
                func_indent = len(line) - len(stripped)

        # Check for TODO/FIXME/HACK
        for i, line in enumerate(lines):
            upper = line.upper()
            if "TODO" in upper or "FIXME" in upper:
                issues.append(HealthIssue(
                    file=rel_path,
                    line=i + 1,
                    severity="info",
                    category="debt",
                    message=f"TODO/FIXME found: {line.strip()[:100]}",
                ))
            elif "HACK" in upper or "XXX" in upper:
                issues.append(HealthIssue(
                    file=rel_path,
                    line=i + 1,
                    severity="warning",
                    category="debt",
                    message=f"HACK/XXX marker found: {line.strip()[:100]}",
                ))

        # Check for very long lines
        for i, line in enumerate(lines):
            if len(line.rstrip()) > 200:
                issues.append(HealthIssue(
                    file=rel_path,
                    line=i + 1,
                    severity="info",
                    category="style",
                    message=f"Line length {len(line.rstrip())} exceeds 200 chars.",
                ))

        return issues

    def _is_source_file(self, filename: str) -> bool:
        """Check if a file is a source code file."""
        ext = os.path.splitext(filename)[1].lower()
        return ext in {
            ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".go",
            ".rs", ".rb", ".cpp", ".c", ".h", ".cs", ".php",
        }
