"""Code summarizer with caching for reduced token consumption."""

import hashlib
import json
import os
import time
from typing import Optional

from code_evolver.utils.logger import get_logger

logger = get_logger(__name__)


class SummaryCache:
    """Caches code summaries to avoid re-processing unchanged files."""

    def __init__(self, config):
        self.config = config
        self._cache: dict = {}
        self._cache_dir = os.path.join(".code_evolver", "cache")
        self._load_cache()

    def get(self, file_path: str) -> Optional[str]:
        """Get cached summary for a file, or None if not cached / stale."""
        entry = self._cache.get(file_path)
        if entry is None:
            return None

        # Check TTL
        ttl_hours = self.config.agents.cache_ttl_hours
        if time.time() - entry["timestamp"] > ttl_hours * 3600:
            return None

        # Check file hash
        current_hash = self._file_hash(file_path)
        if current_hash != entry["hash"]:
            return None

        return entry["summary"]

    def put(self, file_path: str, summary: str):
        """Cache a summary for a file."""
        self._cache[file_path] = {
            "summary": summary,
            "hash": self._file_hash(file_path),
            "timestamp": time.time(),
        }
        self._save_cache()

    def _file_hash(self, file_path: str) -> str:
        """Compute hash of file content."""
        try:
            with open(file_path, "rb") as f:
                return hashlib.md5(f.read()).hexdigest()
        except (OSError, IOError):
            return ""

    def _load_cache(self):
        """Load cache from disk."""
        cache_file = os.path.join(self._cache_dir, "summaries.json")
        if os.path.exists(cache_file):
            try:
                with open(cache_file, "r") as f:
                    self._cache = json.load(f)
            except (json.JSONDecodeError, OSError):
                self._cache = {}

    def _save_cache(self):
        """Save cache to disk."""
        os.makedirs(self._cache_dir, exist_ok=True)
        cache_file = os.path.join(self._cache_dir, "summaries.json")
        try:
            with open(cache_file, "w") as f:
                json.dump(self._cache, f, indent=2)
        except OSError as e:
            logger.warning(f"Failed to save cache: {e}")
