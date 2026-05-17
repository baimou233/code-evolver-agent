"""Git client wrapper for common operations."""

import os
from typing import List, Optional

from code_evolver.utils.logger import get_logger

logger = get_logger(__name__)


class GitClient:
    """Wrapper around GitPython for common git operations."""

    def __init__(self, config):
        self.config = config

    def get_repo(self, repo_path: str):
        """Open a git repository."""
        import git
        return git.Repo(repo_path)

    def get_changed_files(self, repo_path: str, ref: str = "HEAD") -> List[str]:
        """Get list of changed files compared to a ref."""
        try:
            repo = self.get_repo(repo_path)
            diff = repo.head.commit.diff(ref)
            return [d.a_path or d.b_path for d in diff]
        except Exception as e:
            logger.warning(f"Cannot get changed files: {e}")
            return []

    def create_branch(self, repo_path: str, branch_name: str) -> bool:
        """Create and checkout a new branch."""
        try:
            repo = self.get_repo(repo_path)
            repo.create_head(branch_name).checkout()
            return True
        except Exception as e:
            logger.error(f"Cannot create branch {branch_name}: {e}")
            return False

    def commit(self, repo_path: str, message: str, files: List[str]) -> bool:
        """Stage files and create a commit."""
        try:
            repo = self.get_repo(repo_path)
            repo.index.add(files)
            repo.index.commit(message)
            return True
        except Exception as e:
            logger.error(f"Cannot commit: {e}")
            return False

    def get_current_branch(self, repo_path: str) -> Optional[str]:
        """Get the current branch name."""
        try:
            repo = self.get_repo(repo_path)
            return str(repo.active_branch)
        except Exception:
            return None
