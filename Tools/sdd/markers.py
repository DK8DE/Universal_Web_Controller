"""Findet implements-/verifies-Markierungen im Quelltext."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

from .io import read_text
from .paths import CODE_SUFFIXES, SKIP_DIR_NAMES, SOURCE_ROOTS

IMPLEMENTS_RE = re.compile(r"implements:\s*([A-Z][A-Z0-9]{1,11}-[0-9]{3,})", re.IGNORECASE)
VERIFIES_RE = re.compile(r"verifies:\s*([A-Z][A-Z0-9]{1,11}-[0-9]{3,})", re.IGNORECASE)


def iter_source_files(root: Path) -> Iterable[Path]:
    found: list[Path] = []
    for relative in SOURCE_ROOTS:
        base = root / relative
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file():
                continue
            if any(part in SKIP_DIR_NAMES for part in path.parts):
                continue
            if path.suffix.lower() in CODE_SUFFIXES:
                found.append(path)
    found.sort(key=lambda path: path.relative_to(root).as_posix())
    return found


def collect_markers(root: Path) -> dict[str, list[dict[str, str]]]:
    implements: list[dict[str, str]] = []
    verifies: list[dict[str, str]] = []
    for path in iter_source_files(root):
        try:
            text = read_text(path)
        except UnicodeDecodeError:
            continue
        relative = path.relative_to(root).as_posix()
        for match in IMPLEMENTS_RE.finditer(text):
            implements.append({"id": match.group(1).upper(), "path": relative})
        for match in VERIFIES_RE.finditer(text):
            verifies.append({"id": match.group(1).upper(), "path": relative})
    implements.sort(key=lambda item: (item["id"], item["path"]))
    verifies.sort(key=lambda item: (item["id"], item["path"]))
    return {"implements": implements, "verifies": verifies}
