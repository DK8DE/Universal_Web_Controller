"""Erzeugt den grafischen Entwicklungsmonitor."""

from __future__ import annotations

import argparse
import html
from pathlib import Path
from typing import Any

from .catalog import load_catalog
from .coverage import check_coverage
from .io import load_json, write_text
from .paths import find_root, generated_dir
from .validate import validate_root


def _percent_label(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value:.1f} %".replace(".0 %", " %")


def _bar(value: float | None) -> str:
    width = 0 if value is None else max(0, min(100, value))
    return f'<div class="bar"><span style="width:{width}%"></span></div>'


def _area_rows(catalog: dict[str, Any], coverage: dict[str, Any]) -> str:
    modules = catalog["architecture"].get("modules", [])
    if not modules:
        return (
            "<tr><td colspan='3'>Noch keine Module in ARCHITECTURE.json erfasst. "
            "Bereichsstände erscheinen erst nach der Spezifikationsüberführung.</td></tr>"
        )
    requirements = {item["id"]: item for item in catalog["requirements"].get("requirements", [])}
    rows = []
    for module in modules:
        req_ids = module.get("requirements", [])
        total = len(req_ids)
        done = 0
        for req_id in req_ids:
            item = requirements.get(req_id)
            if item and item.get("status") in {"implementiert", "verifiziert"}:
                done += 1
        percent = None if total == 0 else round((done / total) * 100, 1)
        rows.append(
            "<tr>"
            f"<td>{html.escape(module['name'])}</td>"
            f"<td>{_percent_label(percent)}</td>"
            f"<td>{_bar(percent)}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def render_status(root: Path) -> str:
    catalog = load_catalog(root)
    coverage = check_coverage(root)
    validation = validate_root(root)
    graph_path = generated_dir(root) / "PROJECT_GRAPH.json"
    graph = load_json(graph_path) if graph_path.is_file() else {"stats": {"nodes": 0, "edges": 0}}
    project = catalog["project"]
    counts = coverage["counts"]
    spec_state = "Bestanden" if validation["ok"] else "Fehlgeschlagen"
    impl_state = "Nicht begonnen" if not project["implementation_started"] else "In Arbeit"
    hardware = catalog["hardware"]
    hardware_count = sum(len(hardware.get(key, [])) for key in ("boards", "gpios", "buses", "devices", "connectors"))
    hw_state = "Überführt, Prüfung ausstehend" if hardware_count else "Ausstehend"
    return f"""<!doctype html>
<html lang="de">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>DK8DE Development Monitor</title>
  <style>
    :root {{ color-scheme: light dark; --bg:#0b1220; --fg:#e5eefc; --muted:#93a4bf; --card:#152238; --line:#2a3b57; --accent:#38bdf8; --ok:#34d399; --wait:#fbbf24; }}
    body {{ margin:0; font-family: system-ui, sans-serif; background:var(--bg); color:var(--fg); }}
    main {{ max-width: 980px; margin: 0 auto; padding: 28px 20px 48px; }}
    h1 {{ margin: 0 0 6px; }}
    .muted {{ color: var(--muted); }}
    .grid {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; margin: 20px 0; }}
    .card {{ background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 14px 16px; }}
    .card strong {{ display:block; font-size: 28px; }}
    table {{ width:100%; border-collapse: collapse; }}
    th, td {{ text-align:left; padding: 10px 8px; border-bottom: 1px solid var(--line); }}
    .bar {{ height: 8px; background: #0f1b2e; border-radius: 99px; overflow: hidden; }}
    .bar span {{ display:block; height:100%; background: var(--accent); }}
    .ok {{ color: var(--ok); }}
    .wait {{ color: var(--wait); }}
  </style>
</head>
<body>
  <main>
    <p class="muted">DK8DE · Development Monitor</p>
    <h1>{html.escape(project["name"])}</h1>
    <p class="muted">Phase: {html.escape(project["phase"])} · Werte stammen nur aus Spec, Nachweisen und Tests.</p>
    <div class="grid">
      <div class="card"><strong>{counts["requirements"]}</strong><span>Anforderungen</span></div>
      <div class="card"><strong>{counts["implemented"]}</strong><span>Implementiert</span></div>
      <div class="card"><strong>{_percent_label(coverage["percent"]["tested"])}</strong><span>Testabdeckung</span></div>
      <div class="card"><strong>{graph["stats"].get("nodes", 0)}</strong><span>Graphknoten</span></div>
    </div>
    <section class="card">
      <h2>Bereiche</h2>
      <table>
        <thead><tr><th>Bereich</th><th>Stand</th><th></th></tr></thead>
        <tbody>
          {_area_rows(catalog, coverage)}
        </tbody>
      </table>
    </section>
    <section class="card" style="margin-top:16px">
      <h2>Prüfungen</h2>
      <table>
        <tbody>
          <tr><td>Spezifikationsvalidator</td><td class="{"ok" if validation["ok"] else "wait"}">{spec_state}</td></tr>
          <tr><td>Implementierung</td><td class="wait">{impl_state}</td></tr>
          <tr><td>Hardware-Validierung</td><td class="wait">{hw_state}</td></tr>
        </tbody>
      </table>
    </section>
  </main>
</body>
</html>
"""


def write_report(root: Path) -> Path:
    path = generated_dir(root) / "DEVELOPMENT_STATUS.html"
    write_text(path, render_status(root))
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Entwicklungsmonitor erzeugen")
    parser.add_argument("--root", type=Path, default=None)
    args = parser.parse_args(argv)
    root = find_root(args.root)
    path = write_report(root)
    print(f"Entwicklungsmonitor geschrieben: {path.relative_to(root).as_posix()}")
    return 0
