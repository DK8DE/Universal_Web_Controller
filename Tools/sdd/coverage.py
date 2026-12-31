"""Abdeckung von Anforderungen, Implementierung und Tests."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from .catalog import load_catalog, requirement_map
from .io import dump_json
from .markers import collect_markers
from .paths import find_root, generated_dir


IMPLEMENTED_STATES = {"implementiert", "verifiziert"}
PASSED_TEST_STATES = {"bestanden"}


def check_coverage(root: Path) -> dict[str, Any]:
    catalog = load_catalog(root)
    requirements = requirement_map(catalog)
    tests = catalog["test_matrix"].get("tests", [])
    markers = collect_markers(root)

    implemented_ids = {
        item["id"]
        for item in requirements.values()
        if item.get("status") in IMPLEMENTED_STATES
    }
    implemented_ids.update(marker["id"] for marker in markers["implements"])

    planned_ids = {req_id for test in tests for req_id in test.get("requirements", [])}
    tested_ids = {
        req_id
        for test in tests
        if test.get("status") in PASSED_TEST_STATES
        for req_id in test.get("requirements", [])
    }
    tested_ids.update(marker["id"] for marker in markers["verifies"])

    missing_tests = sorted(req_id for req_id in requirements if req_id not in planned_ids and req_id not in tested_ids)
    unimplemented = sorted(
        req_id
        for req_id, item in requirements.items()
        if item.get("status") not in {"verworfen", "zurueckgestellt"} and req_id not in implemented_ids
    )
    unknown_marker_ids = sorted(
        {
            marker["id"]
            for marker in markers["implements"] + markers["verifies"]
            if marker["id"] not in requirements
        }
    )
    failed_tests = sorted(test["id"] for test in tests if test.get("status") == "fehlgeschlagen")

    total = len(requirements)
    implemented = len([req_id for req_id in requirements if req_id in implemented_ids])
    covered = len([req_id for req_id in requirements if req_id in tested_ids])

    def ratio(part: int, whole: int) -> float | None:
        if whole == 0:
            return None
        return round((part / whole) * 100, 1)

    result = {
        "schema_version": "1.0.0",
        "generator": "Tools/check_requirements.py",
        "counts": {
            "requirements": total,
            "implemented": implemented,
            "tested": covered,
            "planned_tests": len([req_id for req_id in requirements if req_id in planned_ids]),
            "missing_tests": len(missing_tests),
            "unimplemented": len(unimplemented),
            "failed_tests": len(failed_tests),
        },
        "percent": {
            "implemented": ratio(implemented, total),
            "tested": ratio(covered, total),
        },
        "missing_tests": missing_tests,
        "unimplemented": unimplemented,
        "unknown_marker_ids": unknown_marker_ids,
        "failed_tests": failed_tests,
        "markers": markers,
    }
    dump_json(generated_dir(root) / "REQUIREMENTS_STATUS.json", result)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Anforderungsabdeckung prüfen")
    parser.add_argument("--root", type=Path, default=None)
    args = parser.parse_args(argv)
    root = find_root(args.root)
    result = check_coverage(root)
    counts = result["counts"]
    print(
        "Abdeckung: "
        f"{counts['requirements']} Anforderungen, "
        f"{counts['implemented']} implementiert, "
        f"{counts['tested']} mit bestandenem Test, "
        f"{counts['failed_tests']} fehlgeschlagene Tests."
    )
    if result["unknown_marker_ids"]:
        print("Unbekannte Marker-IDs: " + ", ".join(result["unknown_marker_ids"]))
        return 1
    return 0
