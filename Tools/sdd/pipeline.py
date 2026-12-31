"""Gesamte SDD-Pipeline."""

from __future__ import annotations

import argparse
from pathlib import Path

from .context import generate_context
from .coverage import check_coverage
from .graph import write_graph
from .paths import find_root
from .report import write_report
from .validate import validate_root


def run_pipeline(root: Path) -> int:
    validation = validate_root(root)
    for warning in validation["warnings"]:
        print(f"WARNUNG: {warning}")
    if not validation["ok"]:
        for error in validation["errors"]:
            print(f"FEHLER: {error}")
        print("Pipeline abgebrochen: Validierung fehlgeschlagen.")
        return 1

    graph = write_graph(root)
    generate_context(root)
    coverage = check_coverage(root)
    write_report(root)
    print(
        "Pipeline abgeschlossen: "
        f"{validation['counts']['requirements']} Anforderungen, "
        f"{graph['stats']['nodes']} Graphknoten, "
        f"{coverage['counts']['implemented']} implementiert."
    )
    if coverage["unknown_marker_ids"]:
        print("Unbekannte Marker-IDs: " + ", ".join(coverage["unknown_marker_ids"]))
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SDD-Pipeline ausführen")
    parser.add_argument("--root", type=Path, default=None)
    args = parser.parse_args(argv)
    return run_pipeline(find_root(args.root))
