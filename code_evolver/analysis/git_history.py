"""Git history analysis for understanding code evolution patterns."""

import os
from dataclasses import dataclass, field
from typing import List, Optional

from code_evolver.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class CommitInfo:
    """Information about a single commit."""
    hash: str
    message: str
    author: str
    date: str
    files: List[str] = field(default_factory=list)
    insertions: int = 0
    deletions: int = 0


@dataclass
class GitContext:
    """Git context gathered for analysis."""
    recent_changes: List[CommitInfo] = field(default_factory=list)
    hot_files: List[str] = field(default_factory=list)  # Frequently changed files
    contributors: List[str] = field(default_factory=list)


class GitAnalyzer:
    """Analyzes git history for code evolution patterns."""

    def __init__(self, config):
        self.config = config

    def get_recent_changes(
        self, repo_path: str, limit: int = 50
    ) -> GitContext:
        """Get recent git history and identify patterns."""
        context = GitContext()

        try:
            import git
            repo = git.Repo(repo_path)
        except Exception as e:
            logger.warning(f"Cannot open git repo: {e}")
            return context

        # Get recent commits
        for commit in repo.iter_commits(max_count=limit):
            files = list(commit.stats.files.keys())
            info = CommitInfo(
                hash=commit.hexsha[:8],
                message=commit.message.strip().split("\n")[0],
                author=str(commit.author),
                date=str(commit.committed_datetime),
                files=files,
                insertions=commit.stats.total.get("insertions", 0),
                deletions=commit.stats.total.get("deletions", 0),
            )
            context.recent_changes.append(info)

        # Identify hot files (most frequently changed)
        file_freq = {}
        for commit in context.recent_changes:
            for f in commit.files:
                file_freq[f] = file_freq.get(f, 0) + 1

        context.hot_files = sorted(
            file_freq.keys(), key=lambda f: -file_freq[f]
        )[:20]

        # Unique contributors
        context.contributors = list(set(
            c.author for c in context.recent_changes
        ))

        return context

    def get_file_history(
        self, repo_path: str, file_path: str, limit: int = 20
    ) -> List[CommitInfo]:
        """Get change history for a specific file."""
        try:
            import git
            repo = git.Repo(repo_path)
        except Exception:
            return []

        commits = []
        for commit in repo.iter_commits(paths=file_path, max_count=limit):
            commits.append(CommitInfo(
                hash=commit.hexsha[:8],
                message=commit.message.strip().split("\n")[0],
                author=str(commit.author),
                date=str(commit.committed_datetime),
                files=[file_path],
            ))
        return commits
