"""Projektpfade relativ zum Repository-Wurzelverzeichnis."""

from __future__ import annotations

from pathlib import Path

SPEC_FILES = {
    "project": "Spec/PROJECT.json",
    "requirements": "Spec/REQUIREMENTS.json",
    "hardware": "Spec/HARDWARE.json",
    "architecture": "Spec/ARCHITECTURE.json",
    "protocol": "Spec/PROTOCOL.json",
    "tasks": "Spec/TASKS.json",
    "test_matrix": "Spec/TEST_MATRIX.json",
    "dependencies": "Spec/DEPENDENCIES.json",
    "id_system": "Spec/ID_SYSTEM.json",
    "review_rules": "Spec/REVIEW_RULES.json",
}

SCHEMA_FILES = {
    "project": "Spec/Schemas/project.schema.json",
    "requirements": "Spec/Schemas/requirements.schema.json",
    "hardware": "Spec/Schemas/hardware.schema.json",
    "architecture": "Spec/Schemas/architecture.schema.json",
    "protocol": "Spec/Schemas/protocol.schema.json",
    "tasks": "Spec/Schemas/tasks.schema.json",
    "test_matrix": "Spec/Schemas/test_matrix.schema.json",
    "dependencies": "Spec/Schemas/dependencies.schema.json",
    "id_system": "Spec/Schemas/id_system.schema.json",
    "review_rules": "Spec/Schemas/review_rules.schema.json",
}

SOURCE_ROOTS = (
    "Firmware",
    "JavaScript",
    "Python",
    "WebConfig",
    "Tests",
    "Tools",
)

SKIP_DIR_NAMES = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "node_modules",
    "Generated",
    "build",
    "dist",
}

CODE_SUFFIXES = {
    ".py",
    ".js",
    ".mjs",
    ".cjs",
    ".ts",
    ".c",
    ".h",
    ".cc",
    ".cpp",
    ".hpp",
    ".cxx",
}


def find_root(start: Path | None = None) -> Path:
    """Findet das Repository anhand von AGENTS.md und Spec/."""
    current = (start or Path.cwd()).resolve()
    for candidate in (current, *current.parents):
        if (candidate / "AGENTS.md").is_file() and (candidate / "Spec").is_dir():
            return candidate
    tools_dir = Path(__file__).resolve().parents[1]
    repo = tools_dir.parent
    if (repo / "AGENTS.md").is_file() and (repo / "Spec").is_dir():
        return repo
    raise FileNotFoundError("Repository-Wurzel mit AGENTS.md und Spec/ wurde nicht gefunden.")


def generated_dir(root: Path) -> Path:
    path = root / "Generated"
    path.mkdir(parents=True, exist_ok=True)
    return path
