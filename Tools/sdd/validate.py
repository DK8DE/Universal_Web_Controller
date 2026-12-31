"""Validierung der Spec-Gerüste und Querverweise."""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Any

from .catalog import hardware_ids, load_catalog, module_map, protocol_ids, requirement_map
from .html_toc import read_html_toc
from .io import load_json
from .paths import SCHEMA_FILES, SPEC_FILES, find_root
from .schema import load_registry, validate_instance


def _duplicates(values: list[str]) -> list[str]:
    seen: set[str] = set()
    dupes: list[str] = []
    for value in values:
        if value in seen and value not in dupes:
            dupes.append(value)
        seen.add(value)
    return dupes


def _check_ids(kind: str, values: list[str], pattern: str, errors: list[str]) -> None:
    compiled = re.compile(pattern)
    for value in values:
        if not compiled.match(value):
            errors.append(f"{kind}: ungültige ID '{value}'")
    for value in _duplicates(values):
        errors.append(f"{kind}: doppelte ID '{value}'")


def validate_root(root: Path) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    for relative in list(SPEC_FILES.values()) + list(SCHEMA_FILES.values()):
        if not (root / relative).is_file():
            errors.append(f"Datei fehlt: {relative}")
    if errors:
        return {"ok": False, "errors": errors, "warnings": warnings}

    catalog = load_catalog(root)
    registry = load_registry(root / "Spec" / "Schemas")
    for key, relative in SCHEMA_FILES.items():
        schema = load_json(root / relative)
        for message in validate_instance(catalog[key], schema, registry):
            errors.append(f"{SPEC_FILES[key]}: {message}")

    project = catalog["project"]
    spec_source = project["spec_source"]
    spec_path = root / spec_source
    if not spec_path.is_file():
        errors.append(f"Verbindliche Spezifikation fehlt: {spec_source}")

    for key in ("requirements", "hardware", "architecture", "protocol"):
        source = catalog[key].get("spec_source")
        if source and source != spec_source:
            errors.append(f"{SPEC_FILES[key]}: spec_source weicht von PROJECT.json ab")

    id_system = catalog["id_system"]
    kinds = id_system["kinds"]
    requirements = catalog["requirements"].get("requirements", [])
    tests = catalog["test_matrix"].get("tests", [])
    tasks = catalog["tasks"].get("tasks", [])
    modules = catalog["architecture"].get("modules", [])

    _check_ids("Anforderung", [item["id"] for item in requirements], kinds["requirement"]["pattern"], errors)
    _check_ids("Test", [item["id"] for item in tests], kinds["test"]["pattern"], errors)
    _check_ids("Aufgabe", [item["id"] for item in tasks], kinds["task"]["pattern"], errors)
    _check_ids("Modul", [item["id"] for item in modules], kinds["module"]["pattern"], errors)
    _check_ids("Hardware", sorted(hardware_ids(catalog)), kinds["hardware"]["pattern"], errors)
    _check_ids("Protokoll", sorted(protocol_ids(catalog)), kinds["protocol"]["pattern"], errors)

    reqs = requirement_map(catalog)
    mods = module_map(catalog)
    hw_ids = hardware_ids(catalog)
    cmd_ids = protocol_ids(catalog)
    task_ids = {item["id"] for item in tasks}

    toc = read_html_toc(spec_path) if spec_path.is_file() else {"anchors": [], "headings": []}
    anchors = set(toc["anchors"])

    for item in requirements:
        for dep in item.get("depends_on", []):
            if dep not in reqs:
                errors.append(f"{item['id']}: unbekannte Abhängigkeit {dep}")
        for module_id in item.get("modules", []):
            if module_id not in mods:
                errors.append(f"{item['id']}: unbekanntes Modul {module_id}")
        for hardware_id in item.get("hardware_refs", []):
            if hardware_id not in hw_ids:
                errors.append(f"{item['id']}: unbekannte Hardware {hardware_id}")
        for protocol_id in item.get("protocol_refs", []):
            if protocol_id not in cmd_ids:
                errors.append(f"{item['id']}: unbekannter Protokollbefehl {protocol_id}")
        for ref in item.get("spec_refs", []):
            anchor = ref.get("anchor")
            if anchor and anchors and anchor not in anchors:
                errors.append(f"{item['id']}: Anker '{anchor}' fehlt in der HTML-Spezifikation")

    for item in tests:
        for req_id in item.get("requirements", []):
            if req_id not in reqs:
                errors.append(f"{item['id']}: unbekannte Anforderung {req_id}")

    for item in tasks:
        for req_id in item.get("requirements", []):
            if req_id not in reqs:
                errors.append(f"{item['id']}: unbekannte Anforderung {req_id}")
        for dep in item.get("depends_on", []):
            if dep not in task_ids:
                errors.append(f"{item['id']}: unbekannte Aufgabe {dep}")

    for item in modules:
        for dep in item.get("depends_on", []):
            if dep not in mods:
                errors.append(f"{item['id']}: unbekanntes Modul {dep}")
        for req_id in item.get("requirements", []):
            if req_id not in reqs:
                errors.append(f"{item['id']}: unbekannte Anforderung {req_id}")

    for item in catalog["architecture"].get("interfaces", []):
        provider = item.get("provider")
        if provider and provider not in mods:
            errors.append(f"Schnittstelle {item.get('id')}: unbekannter Anbieter {provider}")
        for consumer in item.get("consumers", []):
            if consumer not in mods:
                errors.append(f"Schnittstelle {item.get('id')}: unbekannter Nutzer {consumer}")

    if not requirements:
        warnings.append("REQUIREMENTS.json enthält noch keine Anforderungen. Die Spezifikation ist noch nicht überführt.")
    if project.get("implementation_started") and not requirements:
        errors.append("implementation_started ist gesetzt, obwohl keine Anforderungen überführt sind.")

    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "counts": {
            "requirements": len(requirements),
            "tests": len(tests),
            "tasks": len(tasks),
            "modules": len(modules),
            "html_headings": len(toc["headings"]),
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Spezifikationsgerüst validieren")
    parser.add_argument("--root", type=Path, default=None)
    args = parser.parse_args(argv)
    root = find_root(args.root)
    result = validate_root(root)
    for warning in result["warnings"]:
        print(f"WARNUNG: {warning}")
    for error in result["errors"]:
        print(f"FEHLER: {error}")
    if result["ok"]:
        counts = result["counts"]
        print(
            "Validierung erfolgreich: "
            f"{counts['requirements']} Anforderungen, "
            f"{counts['tests']} Tests, "
            f"{counts['tasks']} Aufgaben, "
            f"{counts['modules']} Module."
        )
        return 0
    print("Validierung fehlgeschlagen.")
    return 1
