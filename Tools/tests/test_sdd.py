from __future__ import annotations

import json
import shutil
from pathlib import Path

from conftest import REPO_ROOT
from sdd.context import generate_context
from sdd.coverage import check_coverage
from sdd.graph import build_graph, write_graph
from sdd.markers import iter_source_files
from sdd.pipeline import run_pipeline
from sdd.spec_sections import extract_section
from sdd.validate import validate_root


def _copy_repo_skeleton(tmp_path: Path) -> Path:
    shutil.copytree(REPO_ROOT / "Spec", tmp_path / "Spec")
    empty_docs = {
        "REQUIREMENTS.json": {
            "schema_version": "1.0.0",
            "spec_source": "Doku/Spezifikation_Universal_Controller.html",
            "requirements": [],
        },
        "HARDWARE.json": {
            "schema_version": "1.0.0",
            "spec_source": "Doku/Spezifikation_Universal_Controller.html",
            "boards": [],
            "gpios": [],
            "buses": [],
            "devices": [],
            "connectors": [],
            "limits": {},
        },
        "PROTOCOL.json": {
            "schema_version": "1.0.0",
            "spec_source": "Doku/Spezifikation_Universal_Controller.html",
            "commands": [],
            "types": [],
            "events": [],
        },
        "ARCHITECTURE.json": {
            "schema_version": "1.0.0",
            "spec_source": "Doku/Spezifikation_Universal_Controller.html",
            "modules": [],
            "interfaces": [],
        },
        "TEST_MATRIX.json": {"schema_version": "1.0.0", "tests": []},
        "TASKS.json": {"schema_version": "1.0.0", "tasks": []},
        "DEPENDENCIES.json": {"schema_version": "1.0.0", "repositories": [], "packages": []},
    }
    for name, payload in empty_docs.items():
        (tmp_path / "Spec" / name).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    (tmp_path / "AGENTS.md").write_text("# Test\n", encoding="utf-8")
    doku = tmp_path / "Doku"
    doku.mkdir()
    (doku / "Spezifikation_Universal_Controller.html").write_text(
        "<html><body><h2 id='kapitel-1'>1. Testkapitel</h2></body></html>",
        encoding="utf-8",
    )
    for name in ("Firmware", "JavaScript", "Python", "WebConfig", "Tests", "Tools"):
        (tmp_path / name).mkdir()
    return tmp_path


def test_requirement_catalog_is_valid() -> None:
    result = validate_root(REPO_ROOT)
    assert result["ok"] is True
    assert result["counts"]["requirements"] > 0


def test_invalid_requirement_id_is_rejected(tmp_path: Path) -> None:
    root = _copy_repo_skeleton(tmp_path)
    path = root / "Spec" / "REQUIREMENTS.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["requirements"].append(
        {
            "id": "ungueltig",
            "title": "Beispiel",
            "statement": "Beispielhafte Aussage",
            "status": "geplant",
            "spec_refs": [{"chapter": "1"}],
        }
    )
    path.write_text(json.dumps(data), encoding="utf-8")
    result = validate_root(root)
    assert result["ok"] is False
    assert any("REQUIREMENTS.json" in error or "ungültige ID" in error for error in result["errors"])


def test_unknown_requirement_reference_is_rejected(tmp_path: Path) -> None:
    root = _copy_repo_skeleton(tmp_path)
    path = root / "Spec" / "TEST_MATRIX.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["tests"].append(
        {
            "id": "T-PREFIX-001",
            "title": "Beispieltest",
            "status": "geplant",
            "requirements": ["PREFIX-001"],
        }
    )
    path.write_text(json.dumps(data), encoding="utf-8")
    result = validate_root(root)
    assert result["ok"] is False
    assert any("PREFIX-001" in error for error in result["errors"])


def test_pipeline_writes_generated_files(tmp_path: Path) -> None:
    root = _copy_repo_skeleton(tmp_path)
    tools_src = REPO_ROOT / "Tools" / "sdd"
    shutil.copytree(tools_src, root / "Tools" / "sdd")
    assert run_pipeline(root) == 0
    generated = root / "Generated"
    for name in (
        "PROJECT_INDEX.md",
        "PROJECT_GRAPH.json",
        "PROJECT_GRAPH.html",
        "DEVELOPMENT_STATUS.html",
        "DEPENDENCIES.json",
        "REQUIREMENTS_STATUS.json",
        "CONTEXT/index.json",
    ):
        assert (generated / name).is_file(), name


def test_graph_connects_hardware_and_protocol() -> None:
    graph = build_graph(REPO_ROOT)
    kinds = {edge["kind"] for edge in graph["edges"]}
    assert "uses_hardware" in kinds
    assert "uses_protocol" in kinds
    write_graph(REPO_ROOT)
    html = (REPO_ROOT / "Generated" / "PROJECT_GRAPH.html").read_text(encoding="utf-8")
    assert "Gruppenübersicht" in html
    assert "item-list" in html
    assert "<canvas" not in html
    assert "border-radius: 0" in html
    assert "--accent: #2563eb" in html
    assert "function nodeLink" in html
    assert 'document.getElementById("edges").addEventListener("click"' in html
    assert "nachgewiesen" in html
    assert "if (state.selected && nodesById[state.selected])" in html
    assert "overflow-wrap: anywhere" in html
    assert "table-layout: fixed" in html
    assert ".spec-excerpt table" in html
    assert "table-layout: auto" in html
    assert "function wrapSpecTables" in html
    assert "function softWrap" in html
    assert "Spezifikation zum Punkt" in html
    assert "function extractSection" in html
    diag = next(node for node in graph["nodes"] if node["id"] == "req:DIAG-001")
    assert diag["spec_refs"][0]["anchor"] == "kapitel-18"
    hardware = next(node for node in graph["nodes"] if node["id"] == "hw:HW-GPIO-04")
    assert hardware["spec_refs"][0]["anchor"] == "kapitel-6-2"


def test_spec_section_extracts_text_and_images() -> None:
    html = (REPO_ROOT / "Doku" / "Spezifikation_Universal_Controller.html").read_text(encoding="utf-8")
    basics = extract_section(html, "kapitel-1-1")
    assert basics is not None
    assert "Grundidee" in basics["title"]
    assert "universell einsetzbare" in basics["text"]
    assert "1.2 Mögliche Anwendungsbereiche" not in basics["html"]
    controls = extract_section(html, "kapitel-1-4")
    assert controls is not None
    assert controls["has_images"] is True
    assert "<svg" in controls["html"]
    chapter = extract_section(html, "kapitel-18")
    assert chapter is not None
    assert "kapitel-18-1" in chapter["html"]


def test_source_scan_order_is_stable() -> None:
    files = [path.relative_to(REPO_ROOT).as_posix() for path in iter_source_files(REPO_ROOT)]
    assert files == sorted(files)


def test_duplicate_call_nodes_use_stable_path(tmp_path: Path) -> None:
    root = _copy_repo_skeleton(tmp_path)
    (root / "Tools" / "b_sample.py").write_text("def load():\n    return Path()\n", encoding="utf-8")
    (root / "Tools" / "a_sample.py").write_text("def load():\n    return Path()\n", encoding="utf-8")
    graph = build_graph(root)
    node = next(item for item in graph["nodes"] if item["id"] == "call:Path")
    assert node["path"] == "Tools/a_sample.py"


def test_graph_marks_python_imports_as_proven(tmp_path: Path) -> None:
    root = _copy_repo_skeleton(tmp_path)
    sample = root / "Tools" / "sample.py"
    sample.write_text("import json\n\ndef load():\n    return json.loads('{}')\n", encoding="utf-8")
    graph = build_graph(root)
    proven_imports = [
        edge for edge in graph["edges"] if edge["kind"] == "imports" and edge["evidence"] == "proven"
    ]
    assert proven_imports
    suspected_calls = [
        edge for edge in graph["edges"] if edge["kind"] == "calls" and edge["evidence"] == "suspected"
    ]
    assert suspected_calls


def test_coverage_catalog_is_specified_but_unimplemented() -> None:
    result = check_coverage(REPO_ROOT)
    assert result["counts"]["requirements"] > 0
    assert result["counts"]["implemented"] == 0
    assert result["percent"]["implemented"] == 0.0
    assert result["percent"]["tested"] == 0.0
    assert result["counts"]["missing_tests"] == 0


def test_context_for_unknown_requirement_fails(tmp_path: Path) -> None:
    root = _copy_repo_skeleton(tmp_path)
    try:
        generate_context(root, "PREFIX-001")
    except KeyError as error:
        assert error.args[0] == "PREFIX-001"
    else:
        raise AssertionError("Unbekannte Anforderung muss fehlschlagen")
