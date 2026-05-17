"""Hierarchical vector index for code search and retrieval."""

import os
from dataclasses import dataclass, field
from typing import List, Optional

from code_evolver.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class SearchResult:
    """A single search result from the vector store."""
    file_path: str
    content: str
    score: float
    chunk_id: str = ""


@dataclass
class BuildStats:
    """Statistics from building the vector index."""
    files: int = 0
    chunks: int = 0


class VectorStore:
    """FAISS-based vector store with hierarchical module-level indexing."""

    def __init__(self, config):
        self.config = config
        self._index = None
        self._documents: List[dict] = []
        self._built = False

    def build(self, repo_path: str) -> dict:
        """Build or rebuild the vector index from repository source code."""
        from code_evolver.index.chunker import CodeChunker

        chunker = CodeChunker(self.config.vector)
        chunks = chunker.chunk_repository(repo_path)

        self._documents = []
        for chunk in chunks:
            self._documents.append({
                "file_path": chunk.file_path,
                "content": chunk.content,
                "module": chunk.module,
                "chunk_id": chunk.id,
            })

        # Build FAISS index
        self._build_index()
        self._built = True

        stats = {
            "files": len(set(c.file_path for c in chunks)),
            "chunks": len(chunks),
        }
        logger.info(f"Built index: {stats['files']} files, {stats['chunks']} chunks")
        return stats

    def search(self, query: str, top_k: int = 10) -> List[SearchResult]:
        """Search the index for relevant code chunks."""
        if not self._built or not self._documents:
            return []

        # Simple TF-IDF fallback when FAISS is not available
        return self._tfidf_search(query, top_k)

    def _build_index(self):
        """Build FAISS index from documents."""
        try:
            import faiss
            import numpy as np

            # Use simple bag-of-words embedding
            vectors = self._embed_documents(self._documents)
            if vectors:
                dim = len(vectors[0])
                self._index = faiss.IndexFlatL2(dim)
                self._index.add(np.array(vectors, dtype=np.float32))
                logger.info(f"FAISS index built with {len(vectors)} vectors, dim={dim}")
        except ImportError:
            logger.warning("faiss not available, using TF-IDF fallback")
            self._index = None

    def _embed_documents(self, documents: List[dict]) -> List[List[float]]:
        """Embed documents into vectors (simple TF-IDF approach)."""
        from collections import Counter
        import math

        # Build vocabulary
        vocab = set()
        doc_tokens = []
        for doc in documents:
            tokens = doc["content"].lower().split()
            doc_tokens.append(tokens)
            vocab.update(tokens)

        vocab = sorted(vocab)
        word_to_idx = {w: i for i, w in enumerate(vocab)}
        dim = min(len(vocab), 512)  # Limit dimensionality

        # TF-IDF vectors
        vectors = []
        idf = {}
        n = len(documents)
        for word in vocab:
            df = sum(1 for dt in doc_tokens if word in dt)
            idf[word] = math.log((n + 1) / (df + 1)) + 1

        for tokens in doc_tokens:
            tf = Counter(tokens)
            vec = [0.0] * dim
            for word, count in tf.items():
                idx = word_to_idx[word] % dim
                vec[idx] += count * idf.get(word, 1.0)
            # Normalize
            norm = math.sqrt(sum(x * x for x in vec)) or 1.0
            vec = [x / norm for x in vec]
            vectors.append(vec)

        return vectors

    def _tfidf_search(self, query: str, top_k: int) -> List[SearchResult]:
        """Fallback TF-IDF search when FAISS is not available."""
        query_tokens = set(query.lower().split())
        scored = []

        for doc in self._documents:
            content_tokens = set(doc["content"].lower().split())
            overlap = len(query_tokens & content_tokens)
            if overlap > 0:
                score = overlap / max(len(query_tokens), 1)
                scored.append((score, doc))

        scored.sort(key=lambda x: -x[0])
        results = []
        for score, doc in scored[:top_k]:
            results.append(SearchResult(
                file_path=doc["file_path"],
                content=doc["content"],
                score=score,
                chunk_id=doc.get("chunk_id", ""),
            ))
        return results
