"""Semantic code chunker for repository indexing."""

import os
from dataclasses import dataclass
from typing import List

from code_evolver.utils.logger import get_logger

logger = get_logger(__name__)

# File extensions to index
CODE_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".go",
    ".rs", ".rb", ".cpp", ".c", ".h", ".hpp", ".cs",
    ".php", ".swift", ".kt", ".scala", ".sh", ".yaml",
    ".yml", ".json", ".toml", ".md",
}

# Directories to skip
SKIP_DIRS = {
    "node_modules", ".git", "__pycache__", ".venv", "venv",
    "dist", "build", ".next", ".nuxt", "target", "vendor",
    ".code_evolver", ".mypy_cache", ".pytest_cache",
}


@dataclass
class CodeChunk:
    """A semantic chunk of code."""
    id: str
    file_path: str
    content: str
    module: str
    start_line: int = 0
    end_line: int = 0


class CodeChunker:
    """Chunks repository source code into semantic units for indexing."""

    def __init__(self, vector_config):
        self.chunk_size = vector_config.chunk_size
        self.overlap = vector_config.overlap

    def chunk_repository(self, repo_path: str) -> List[CodeChunk]:
        """Walk repository and chunk all source files."""
        chunks = []
        for root, dirs, files in os.walk(repo_path):
            # Skip excluded directories
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]

            for filename in files:
                ext = os.path.splitext(filename)[1].lower()
                if ext not in CODE_EXTENSIONS:
                    continue

                file_path = os.path.join(root, filename)
                rel_path = os.path.relpath(file_path, repo_path)
                module = os.path.dirname(rel_path).replace(os.sep, ".")

                try:
                    file_chunks = self._chunk_file(file_path, rel_path, module)
                    chunks.extend(file_chunks)
                except Exception as e:
                    logger.warning(f"Failed to chunk {rel_path}: {e}")

        logger.info(f"Chunked {len(chunks)} blocks from repository")
        return chunks

    def _chunk_file(
        self, file_path: str, rel_path: str, module: str
    ) -> List[CodeChunk]:
        """Chunk a single file into semantic units."""
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        if not content.strip():
            return []

        # For small files, return as single chunk
        if len(content) <= self.chunk_size:
            return [CodeChunk(
                id=f"{rel_path}:0",
                file_path=rel_path,
                content=content,
                module=module,
                start_line=1,
                end_line=content.count("\n") + 1,
            )]

        # Split into overlapping chunks
        chunks = []
        lines = content.split("\n")
        chunk_lines = self.chunk_size // 80  # Approximate lines per chunk
        overlap_lines = self.overlap // 80

        start = 0
        idx = 0
        while start < len(lines):
            end = min(start + chunk_lines, len(lines))
            chunk_content = "\n".join(lines[start:end])

            chunks.append(CodeChunk(
                id=f"{rel_path}:{idx}",
                file_path=rel_path,
                content=chunk_content,
                module=module,
                start_line=start + 1,
                end_line=end,
            ))

            start = end - overlap_lines
            idx += 1
            if start >= len(lines):
                break

        return chunks
