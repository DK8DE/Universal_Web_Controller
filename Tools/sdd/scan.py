"""Quellcodeanalyse für den Projektgraphen."""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any

from .io import read_text
from .markers import iter_source_files

JS_IMPORT_RE = re.compile(
    r"""(?:import\s+(?:.+?\s+from\s+)?|export\s+.+?\s+from\s+|require\()\s*['"]([^'"]+)['"]""",
    re.MULTILINE,
)
JS_FUNCTION_RE = re.compile(r"\b(?:function\s+([A-Za-z_][\w]*)|([A-Za-z_][\w]*)\s*=\s*(?:async\s*)?\()", re.MULTILINE)
C_INCLUDE_RE = re.compile(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]', re.MULTILINE)
C_FUNCTION_RE = re.compile(
    r"^[A-Za-z_][\w\s\*:]*\s+([A-Za-z_][\w]*)\s*\([^;]*\)\s*\{",
    re.MULTILINE,
)


def _node(node_id: str, kind: str, name: str, path: str, evidence: str) -> dict[str, str]:
    return {
        "id": node_id,
        "kind": kind,
        "name": name,
        "path": path,
        "evidence": evidence,
    }


def _edge(source: str, target: str, kind: str, evidence: str) -> dict[str, str]:
    return {
        "source": source,
        "target": target,
        "kind": kind,
        "evidence": evidence,
    }


def scan_python(path: Path, relative: str) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    nodes: list[dict[str, str]] = []
    edges: list[dict[str, str]] = []
    try:
        tree = ast.parse(read_text(path), filename=relative)
    except (SyntaxError, UnicodeDecodeError):
        return nodes, edges

    module_id = f"py:{relative}"
    nodes.append(_node(module_id, "python_module", path.stem, relative, "proven"))

    for item in tree.body:
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
            func_id = f"py:{relative}::{item.name}"
            nodes.append(_node(func_id, "python_function", item.name, relative, "proven"))
            edges.append(_edge(module_id, func_id, "contains", "proven"))
        elif isinstance(item, ast.ClassDef):
            class_id = f"py:{relative}::{item.name}"
            nodes.append(_node(class_id, "python_class", item.name, relative, "proven"))
            edges.append(_edge(module_id, class_id, "contains", "proven"))
            for child in item.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    method_id = f"py:{relative}::{item.name}.{child.name}"
                    nodes.append(_node(method_id, "python_function", f"{item.name}.{child.name}", relative, "proven"))
                    edges.append(_edge(class_id, method_id, "contains", "proven"))

    for item in ast.walk(tree):
        if isinstance(item, ast.Import):
            for alias in item.names:
                target = f"import:{alias.name}"
                nodes.append(_node(target, "import", alias.name, relative, "proven"))
                edges.append(_edge(module_id, target, "imports", "proven"))
        elif isinstance(item, ast.ImportFrom):
            module = item.module or "."
            target = f"import:{module}"
            nodes.append(_node(target, "import", module, relative, "proven"))
            edges.append(_edge(module_id, target, "imports", "proven"))
        elif isinstance(item, ast.Call):
            name = _call_name(item.func)
            if name:
                target = f"call:{name}"
                nodes.append(_node(target, "call", name, relative, "suspected"))
                edges.append(_edge(module_id, target, "calls", "suspected"))
    return nodes, edges


def _call_name(func: ast.AST) -> str | None:
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        parent = _call_name(func.value)
        return f"{parent}.{func.attr}" if parent else func.attr
    return None


def scan_javascript(path: Path, relative: str) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    nodes: list[dict[str, str]] = []
    edges: list[dict[str, str]] = []
    try:
        text = read_text(path)
    except UnicodeDecodeError:
        return nodes, edges
    module_id = f"js:{relative}"
    nodes.append(_node(module_id, "javascript_module", path.name, relative, "proven"))
    for match in JS_IMPORT_RE.finditer(text):
        target = f"import:{match.group(1)}"
        nodes.append(_node(target, "import", match.group(1), relative, "suspected"))
        edges.append(_edge(module_id, target, "imports", "suspected"))
    for match in JS_FUNCTION_RE.finditer(text):
        name = match.group(1) or match.group(2)
        if not name:
            continue
        func_id = f"js:{relative}::{name}"
        nodes.append(_node(func_id, "javascript_function", name, relative, "suspected"))
        edges.append(_edge(module_id, func_id, "contains", "suspected"))
    return nodes, edges


def scan_c_family(path: Path, relative: str) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    nodes: list[dict[str, str]] = []
    edges: list[dict[str, str]] = []
    try:
        text = read_text(path)
    except UnicodeDecodeError:
        return nodes, edges
    module_id = f"c:{relative}"
    nodes.append(_node(module_id, "c_file", path.name, relative, "proven"))
    for match in C_INCLUDE_RE.finditer(text):
        target = f"include:{match.group(1)}"
        nodes.append(_node(target, "include", match.group(1), relative, "proven"))
        edges.append(_edge(module_id, target, "includes", "proven"))
    for match in C_FUNCTION_RE.finditer(text):
        name = match.group(1)
        if name in {"if", "for", "while", "switch", "return"}:
            continue
        func_id = f"c:{relative}::{name}"
        nodes.append(_node(func_id, "c_function", name, relative, "suspected"))
        edges.append(_edge(module_id, func_id, "contains", "suspected"))
    return nodes, edges


def scan_sources(root: Path) -> dict[str, Any]:
    nodes: list[dict[str, str]] = []
    edges: list[dict[str, str]] = []
    files: list[str] = []
    for path in iter_source_files(root):
        relative = path.relative_to(root).as_posix()
        files.append(relative)
        suffix = path.suffix.lower()
        if suffix == ".py":
            file_nodes, file_edges = scan_python(path, relative)
        elif suffix in {".js", ".mjs", ".cjs", ".ts"}:
            file_nodes, file_edges = scan_javascript(path, relative)
        else:
            file_nodes, file_edges = scan_c_family(path, relative)
        nodes.extend(file_nodes)
        edges.extend(file_edges)
    return {"files": sorted(files), "nodes": nodes, "edges": edges}
