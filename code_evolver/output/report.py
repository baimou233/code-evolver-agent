"""Report generator for code health analysis results."""

import json
from datetime import datetime
from typing import Any, Dict

from code_evolver.utils.logger import get_logger

logger = get_logger(__name__)


class ReportGenerator:
    """Generates human-readable and machine-readable reports."""

    def __init__(self, config):
        self.config = config

    def generate_json(self, data: Dict[str, Any], output_path: str):
        """Generate a JSON report."""
        report = {
            "generated_at": datetime.now().isoformat(),
            "tool": "CodeEvolver Agent",
            "version": "0.1.0",
            **data,
        }

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        logger.info(f"Report saved to {output_path}")

    def generate_markdown(self, data: Dict[str, Any], output_path: str):
        """Generate a Markdown report."""
        lines = [
            "# CodeEvolver Analysis Report",
            f"\nGenerated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
        ]

        if "health_score" in data:
            score = data["health_score"]
            emoji = "🟢" if score >= 80 else "🟡" if score >= 60 else "🔴"
            lines.append(f"## Health Score: {emoji} {score:.1f}/100\n")

        if "metrics" in data:
            lines.append("## Metrics\n")
            lines.append("| Metric | Value |")
            lines.append("|--------|-------|")
            for key, value in data["metrics"].items():
                lines.append(f"| {key} | {value} |")
            lines.append("")

        if "issues" in data:
            issues = data["issues"]
            lines.append(f"## Issues ({len(issues)})\n")
            for issue in issues:
                severity = issue.get("severity", "info")
                emoji = {"critical": "🔴", "error": "🟠", "warning": "🟡"}.get(severity, "🔵")
                lines.append(
                    f"- {emoji} **{issue.get('file', 'N/A')}:{issue.get('line', 0)}** "
                    f"[{issue.get('category', '')}] {issue.get('message', '')}"
                )

        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        logger.info(f"Markdown report saved to {output_path}")
