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
    :root {{ color-scheme: light; --bg:#fff; --fg:#202124; --muted:#60646c; --line:#dedfe2; --soft:#f5f6f7; --accent:#2563eb; --ok:#15803d; --wait:#9a6700; }}
    @media (prefers-color-scheme: dark) {{
      :root {{ color-scheme: dark; --bg:#181a1b; --fg:#f0f0f0; --muted:#a9adb5; --line:#3d4147; --soft:#262a2e; --accent:#85b2ff; --ok:#4ade80; --wait:#fbbf24; }}
    }}
    * {{ box-sizing: border-box; border-radius: 0; }}
    body {{ margin:0; background:var(--bg); color:var(--fg); font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif; font-size: 16px; line-height: 1.65; }}
    main {{ max-width: 920px; margin: 0 auto; padding: 40px 32px 72px; }}
    h1 {{ font-size: clamp(30px, 5vw, 39px); line-height: 1.16; letter-spacing: -.03em; margin: 0 0 12px; font-weight: 720; }}
    h2 {{ font-size: 22px; line-height: 1.35; letter-spacing: -.015em; margin: 0 0 14px; }}
    .muted {{ color: var(--muted); }}
    .grid {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; margin: 20px 0; }}
    .card {{ background: var(--soft); border: 1px solid var(--line); padding: 14px 16px; }}
    .card strong {{ display:block; font-size: 28px; }}
    table {{ width:100%; border-collapse: collapse; font-size: 15px; }}
    th, td {{ text-align:left; padding: 11px 12px; border-bottom: 1px solid var(--line); }}
    th {{ background: var(--soft); font-weight: 650; }}
    .bar {{ height: 8px; background: var(--line); overflow: hidden; }}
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
