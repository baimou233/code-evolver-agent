"""Coupling analysis for detecting module dependencies and tight coupling."""

import os
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Set

from code_evolver.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class CouplingEdge:
    """A coupling relationship between two modules."""
    source: str
    target: str
    weight: int = 1  # Number of import references


@dataclass
class CouplingReport:
    """Coupling analysis report."""
    modules: List[str] = field(default_factory=list)
    edges: List[CouplingEdge] = field(default_factory=list)
    high_coupling_modules: List[str] = field(default_factory=list)
    metrics: Dict[str, float] = field(default_factory=dict)


class CouplingAnalyzer:
    """Analyzes inter-module coupling in a codebase."""

    def __init__(self, config):
        self.config = config

    def analyze(self, repo_path: str) -> CouplingReport:
        """Analyze module coupling across the repository."""
        report = CouplingReport()

        # Build import graph
        import_graph: Dict[str, Set[str]] = defaultdict(set)
        modules = set()

        for root, dirs, files in os.walk(repo_path):
            dirs[:] = [d for d in dirs if d not in {
                "node_modules", ".git", "__pycache__", ".venv",
            }]

            for filename in files:
                if not filename.endswith((".py", ".js", ".ts")):
                    continue

                file_path = os.path.join(root, filename)
                rel_path = os.path.relpath(file_path, repo_path)
                module = self._file_to_module(rel_path)
                modules.add(module)

                imports = self._extract_imports(file_path, filename)
                for imp in imports:
                    import_graph[module].add(imp)

        # Build edges
        edges = []
        for source, targets in import_graph.items():
            for target in targets:
                if target in modules:
                    edges.append(CouplingEdge(source=source, target=target))

        # Find highly coupled modules
        in_degree = defaultdict(int)
        out_degree = defaultdict(int)
        for edge in edges:
            out_degree[edge.source] += 1
            in_degree[edge.target] += 1

        high_coupling = [
            m for m in modules
            if in_degree.get(m, 0) + out_degree.get(m, 0) > 10
        ]

        report.modules = sorted(modules)
        report.edges = edges
        report.high_coupling_modules = high_coupling
        report.metrics = {
            "total_modules": len(modules),
            "total_edges": len(edges),
            "avg_coupling": len(edges) / max(len(modules), 1),
            "high_coupling_count": len(high_coupling),
        }

        return report

    def _file_to_module(self, rel_path: str) -> str:
        """Convert a file path to a module name."""
        parts = rel_path.replace(os.sep, "/").split("/")
        if len(parts) > 1:
            return "/".join(parts[:-1])
        return "root"

    def _extract_imports(self, file_path: str, filename: str) -> Set[str]:
        """Extract import targets from a source file."""
        imports = set()

        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
        except OSError:
            return imports

        for line in lines:
            stripped = line.strip()

            # Python imports
            if filename.endswith(".py"):
                if stripped.startswith("from ") and " import " in stripped:
                    module = stripped.split("from ")[1].split(" import ")[0].strip()
                    imports.add(module)
                elif stripped.startswith("import "):
                    module = stripped.split("import ")[1].split(" as ")[0].split(",")[0].strip()
                    imports.add(module)

            # JS/TS imports
            elif filename.endswith((".js", ".ts", ".jsx", ".tsx")):
                if "from " in stripped and ("import" in stripped or "require" in stripped):
                    if "'" in stripped or '"' in stripped:
                        quote = "'" if "'" in stripped else '"'
                        parts = stripped.split(quote)
                        if len(parts) >= 2:
                            imports.add(parts[1])

        return imports
