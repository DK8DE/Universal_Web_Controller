"""Erzeugt kompakte Kontextdateien zur Tokenreduzierung."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from .catalog import load_catalog, module_map, requirement_map
from .html_toc import read_html_toc
from .io import dump_json, write_text
from .paths import find_root, generated_dir
from .scan import scan_sources


def _index_markdown(root: Path, catalog: dict[str, Any], include_spec_toc: bool) -> str:
    project = catalog["project"]
    requirements = catalog["requirements"].get("requirements", [])
    tests = catalog["test_matrix"].get("tests", [])
    tasks = catalog["tasks"].get("tasks", [])
    modules = catalog["architecture"].get("modules", [])
    lines = [
        f"# {project['name']}",
        "",
        "Kompakte Projektübersicht für Menschen und KI-Systeme.",
        "",
        "## Phase",
        "",
        f"- Phase: `{project['phase']}`",
        f"- Implementierung begonnen: `{'ja' if project['implementation_started'] else 'nein'}`",
        f"- Verbindliche Spezifikation: `{project['spec_source']}`",
        f"- Spec-Version in PROJECT.json: `{project.get('spec_version') or 'noch nicht gesetzt'}`",
        "",
        "## Bestand",
        "",
        f"- Anforderungen: {len(requirements)}",
        f"- Tests: {len(tests)}",
        f"- Aufgaben: {len(tasks)}",
        f"- Module: {len(modules)}",
        f"- Hardwareobjekte: {sum(len(catalog['hardware'].get(key, [])) for key in ('boards', 'gpios', 'buses', 'devices', 'connectors'))}",
        f"- Protokollbefehle: {len(catalog['protocol'].get('commands', []))}",
        "",
    ]
    if requirements:
        prefixes: dict[str, list[str]] = {}
        meanings = {
            item["prefix"]: item.get("meaning", "")
            for item in catalog["id_system"].get("prefixes", [])
        }
        for item in requirements:
            prefix = item["id"].split("-", 1)[0]
            prefixes.setdefault(prefix, []).append(item["id"])
        lines.extend(["## Anforderungen nach Präfix", ""])
        for prefix, ids in prefixes.items():
            meaning = meanings.get(prefix, "")
            label = f"{prefix} – {meaning}" if meaning else prefix
            lines.append(f"- {label}: {len(ids)} ({ids[0]} … {ids[-1]})")
        lines.append("")
    lines.extend(
        [
        "## Zuerst lesen",
        "",
        "1. `AGENTS.md`",
        "2. `Generated/PROJECT_INDEX.md`",
        "3. Nur die zur Aufgabe gehörenden Dateien unter `Spec/` und `Generated/CONTEXT/`",
        "4. Die HTML-Spezifikation nur bei Bedarf",
        "",
        "## Werkzeuge",
        "",
        "- `python Tools/run_sdd.py`",
        "- `python Tools/generate_context.py --requirement PREFIX-001`",
        "",
        "## Hinweise",
        "",
        "- Die HTML-Spezifikation bleibt verbindlich.",
        "- JSON-Kataloge unter `Spec/` sind eine Ableitung der HTML-Spezifikation.",
        "- Leere JSON-Listen bedeuten: Inhalt ist noch nicht überführt.",
        "- Prozentwerte entstehen nur aus Anforderungen, Nachweisen und Tests.",
        ]
    )
    if include_spec_toc:
        toc = read_html_toc(root / project["spec_source"])
        lines.extend(["", "## Kapitel der HTML-Spezifikation", ""])
        for heading in toc["headings"]:
            if heading["level"] == "h2":
                anchor = f"#{heading['id']}" if heading["id"] else ""
                lines.append(f"- {heading['title']} {anchor}".rstrip())
    return "\n".join(lines) + "\n"


def build_requirement_context(catalog: dict[str, Any], requirement_id: str) -> dict[str, Any]:
    requirements = requirement_map(catalog)
    if requirement_id not in requirements:
        raise KeyError(requirement_id)
    requirement = requirements[requirement_id]
    modules = module_map(catalog)
    related_modules = [modules[module_id] for module_id in requirement.get("modules", []) if module_id in modules]
    tests = [
        test
        for test in catalog["test_matrix"].get("tests", [])
        if requirement_id in test.get("requirements", [])
    ]
    tasks = [
        task
        for task in catalog["tasks"].get("tasks", [])
        if requirement_id in task.get("requirements", [])
    ]
    hardware = []
    hardware_ids = set(requirement.get("hardware_refs", []))
    for key in ("boards", "gpios", "buses", "devices", "connectors"):
        hardware.extend(item for item in catalog["hardware"].get(key, []) if item.get("id") in hardware_ids)
    protocol = [
        item
        for item in catalog["protocol"].get("commands", [])
        if item.get("id") in set(requirement.get("protocol_refs", []))
    ]
    depends = [requirements[dep] for dep in requirement.get("depends_on", []) if dep in requirements]
    return {
        "requirement": requirement,
        "depends_on": depends,
        "modules": related_modules,
        "hardware": hardware,
        "protocol": protocol,
        "tests": tests,
        "tasks": tasks,
        "review_rules": catalog["review_rules"]["rules"],
        "rules_file": "AGENTS.md",
    }


def generate_context(
    root: Path,
    requirement_id: str | None = None,
    include_spec_toc: bool = False,
) -> dict[str, Any]:
    catalog = load_catalog(root)
    out = generated_dir(root)
    context_dir = out / "CONTEXT"
    context_dir.mkdir(parents=True, exist_ok=True)

    write_text(out / "PROJECT_INDEX.md", _index_markdown(root, catalog, include_spec_toc))

    scanned = scan_sources(root)
    discovered = {
        "schema_version": "1.0.0",
        "declared": catalog["dependencies"],
        "source_files": scanned["files"],
        "imports": sorted(
            {
                edge["target"]
                for edge in scanned["edges"]
                if edge["kind"] in {"imports", "includes"}
            }
        ),
    }
    dump_json(out / "DEPENDENCIES.json", discovered)

    index = {
        "schema_version": "1.0.0",
        "project": catalog["project"],
        "files": {
            "requirements": "Spec/REQUIREMENTS.json",
            "hardware": "Spec/HARDWARE.json",
            "architecture": "Spec/ARCHITECTURE.json",
            "protocol": "Spec/PROTOCOL.json",
            "tasks": "Spec/TASKS.json",
            "test_matrix": "Spec/TEST_MATRIX.json",
            "review_rules": "Spec/REVIEW_RULES.json",
            "project_index": "Generated/PROJECT_INDEX.md",
        },
        "requirement_ids": [item["id"] for item in catalog["requirements"].get("requirements", [])],
        "note": "Für eine Aufgabe zuerst PROJECT_INDEX.md laden, danach nur den betroffenen Kontext.",
    }
    dump_json(context_dir / "index.json", index)

    written = ["Generated/PROJECT_INDEX.md", "Generated/DEPENDENCIES.json", "Generated/CONTEXT/index.json"]
    if requirement_id:
        package = build_requirement_context(catalog, requirement_id)
        target = context_dir / f"{requirement_id}.json"
        dump_json(target, package)
        written.append(f"Generated/CONTEXT/{requirement_id}.json")
    return {"written": written, "requirement_id": requirement_id}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kompakte Kontextdateien erzeugen")
    parser.add_argument("--root", type=Path, default=None)
    parser.add_argument("--requirement", default=None, help="Anforderungs-ID für ein Kontextpaket")
    parser.add_argument(
        "--include-spec-toc",
        action="store_true",
        help="Kapitelübersicht der HTML-Spezifikation in PROJECT_INDEX.md aufnehmen",
    )
    args = parser.parse_args(argv)
    root = find_root(args.root)
    try:
        result = generate_context(root, args.requirement, args.include_spec_toc)
    except KeyError:
        print(
            f"Anforderung '{args.requirement}' ist nicht in Spec/REQUIREMENTS.json vorhanden. "
            "Die Spezifikation ist noch nicht überführt oder die ID ist unbekannt."
        )
        return 1
    print("Kontext geschrieben:")
    for path in result["written"]:
        print(f"- {path}")
    return 0
