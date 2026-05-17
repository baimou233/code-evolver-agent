"""Dependency analysis for detecting conflicts and outdated packages."""

import os
from dataclasses import dataclass, field
from typing import Dict, List

from code_evolver.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class DependencyInfo:
    """Information about a single dependency."""
    name: str
    version: str
    source: str  # pip | npm | cargo | go
    file: str = ""


@dataclass
class DependencyReport:
    """Dependency analysis report."""
    total: int = 0
    sources: Dict[str, int] = field(default_factory=dict)
    potential_conflicts: List[str] = field(default_factory=list)


class DependencyAnalyzer:
    """Analyzes project dependencies across multiple package managers."""

    def __init__(self, config):
        self.config = config

    def analyze(self, repo_path: str) -> DependencyReport:
        """Analyze all dependencies in the repository."""
        report = DependencyReport()
        all_deps: List[DependencyInfo] = []

        # Python dependencies
        all_deps.extend(self._parse_requirements(repo_path))
        all_deps.extend(self._parse_pyproject(repo_path))

        # Node.js dependencies
        all_deps.extend(self._parse_package_json(repo_path))

        # Rust dependencies
        all_deps.extend(self._parse_cargo_toml(repo_path))

        # Go dependencies
        all_deps.extend(self._parse_go_mod(repo_path))

        report.total = len(all_deps)
        for dep in all_deps:
            report.sources[dep.source] = report.sources.get(dep.source, 0) + 1

        return report

    def _parse_requirements(self, repo_path: str) -> List[DependencyInfo]:
        """Parse Python requirements.txt."""
        deps = []
        req_file = os.path.join(repo_path, "requirements.txt")
        if not os.path.exists(req_file):
            return deps

        with open(req_file, "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and not line.startswith("-"):
                    parts = line.split(">=")[0].split("==")[0].split("<=")[0].strip()
                    deps.append(DependencyInfo(
                        name=parts,
                        version=line,
                        source="pip",
                        file="requirements.txt",
                    ))
        return deps

    def _parse_pyproject(self, repo_path: str) -> List[DependencyInfo]:
        """Parse pyproject.toml dependencies."""
        deps = []
        pyproject = os.path.join(repo_path, "pyproject.toml")
        if not os.path.exists(pyproject):
            return deps

        try:
            import tomllib
        except ImportError:
            try:
                import tomli as tomllib
            except ImportError:
                return deps

        try:
            with open(pyproject, "rb") as f:
                data = tomllib.load(f)

            for dep_str in data.get("project", {}).get("dependencies", []):
                name = dep_str.split(">=")[0].split("==")[0].split("<")[0].strip()
                deps.append(DependencyInfo(
                    name=name, version=dep_str, source="pip", file="pyproject.toml"
                ))
        except Exception as e:
            logger.warning(f"Failed to parse pyproject.toml: {e}")

        return deps

    def _parse_package_json(self, repo_path: str) -> List[DependencyInfo]:
        """Parse Node.js package.json."""
        import json

        deps = []
        pkg_file = os.path.join(repo_path, "package.json")
        if not os.path.exists(pkg_file):
            return deps

        try:
            with open(pkg_file, "r") as f:
                data = json.load(f)

            for section in ["dependencies", "devDependencies"]:
                for name, version in data.get(section, {}).items():
                    deps.append(DependencyInfo(
                        name=name, version=version, source="npm", file="package.json"
                    ))
        except Exception as e:
            logger.warning(f"Failed to parse package.json: {e}")

        return deps

    def _parse_cargo_toml(self, repo_path: str) -> List[DependencyInfo]:
        """Parse Rust Cargo.toml."""
        deps = []
        cargo_file = os.path.join(repo_path, "Cargo.toml")
        if not os.path.exists(cargo_file):
            return deps

        try:
            import tomllib
        except ImportError:
            try:
                import tomli as tomllib
            except ImportError:
                return deps

        try:
            with open(cargo_file, "rb") as f:
                data = tomllib.load(f)

            for name, version in data.get("dependencies", {}).items():
                v = version if isinstance(version, str) else version.get("version", "*")
                deps.append(DependencyInfo(
                    name=name, version=v, source="cargo", file="Cargo.toml"
                ))
        except Exception:
            pass

        return deps

    def _parse_go_mod(self, repo_path: str) -> List[DependencyInfo]:
        """Parse Go go.mod."""
        deps = []
        gomod = os.path.join(repo_path, "go.mod")
        if not os.path.exists(gomod):
            return deps

        with open(gomod, "r") as f:
            in_require = False
            for line in f:
                line = line.strip()
                if line == "require (":
                    in_require = True
                    continue
                if line == ")":
                    in_require = False
                    continue
                if in_require and line:
                    parts = line.split()
                    if len(parts) >= 2:
                        deps.append(DependencyInfo(
                            name=parts[0], version=parts[1], source="go", file="go.mod"
                        ))

        return deps
