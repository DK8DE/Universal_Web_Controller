"""Erzeugt den Projektgraphen aus Spec und Quellcode."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from .catalog import load_catalog
from .io import dump_json, write_text
from .markers import collect_markers
from .paths import find_root, generated_dir
from .scan import scan_sources


def _unique(items: list[dict[str, Any]], key: str) -> list[dict[str, Any]]:
    seen: set[str] = set()
    result: list[dict[str, Any]] = []
    for item in items:
        value = item[key]
        if value in seen:
            continue
        seen.add(value)
        result.append(item)
    return result


def build_graph(root: Path) -> dict[str, Any]:
    catalog = load_catalog(root)
    scanned = scan_sources(root)
    markers = collect_markers(root)
    nodes: list[dict[str, Any]] = [
        {
            "id": "project",
            "kind": "project",
            "name": catalog["project"]["name"],
            "path": "Spec/PROJECT.json",
            "evidence": "proven",
        },
        {
            "id": "spec:html",
            "kind": "specification",
            "name": catalog["project"]["spec_source"],
            "path": catalog["project"]["spec_source"],
            "evidence": "proven",
        },
    ]
    edges: list[dict[str, Any]] = [
        {
            "source": "project",
            "target": "spec:html",
            "kind": "documented_by",
            "evidence": "proven",
        }
    ]

    for item in catalog["requirements"].get("requirements", []):
        node_id = f"req:{item['id']}"
        nodes.append(
            {
                "id": node_id,
                "kind": "requirement",
                "name": item["title"],
                "path": "Spec/REQUIREMENTS.json",
                "evidence": "proven",
            }
        )
        edges.append({"source": "spec:html", "target": node_id, "kind": "specifies", "evidence": "proven"})
        for dep in item.get("depends_on", []):
            edges.append({"source": node_id, "target": f"req:{dep}", "kind": "depends_on", "evidence": "proven"})

    for item in catalog["architecture"].get("modules", []):
        node_id = f"mod:{item['id']}"
        nodes.append(
            {
                "id": node_id,
                "kind": "module",
                "name": item["name"],
                "path": item.get("path", "Spec/ARCHITECTURE.json"),
                "evidence": "proven",
            }
        )
        for dep in item.get("depends_on", []):
            edges.append({"source": node_id, "target": f"mod:{dep}", "kind": "depends_on", "evidence": "proven"})
        for req_id in item.get("requirements", []):
            edges.append({"source": node_id, "target": f"req:{req_id}", "kind": "implements", "evidence": "proven"})

    for item in catalog["test_matrix"].get("tests", []):
        node_id = f"test:{item['id']}"
        nodes.append(
            {
                "id": node_id,
                "kind": "test",
                "name": item["title"],
                "path": item.get("path", "Spec/TEST_MATRIX.json"),
                "evidence": "proven",
            }
        )
        for req_id in item.get("requirements", []):
            edges.append({"source": node_id, "target": f"req:{req_id}", "kind": "verifies", "evidence": "proven"})

    for item in catalog["tasks"].get("tasks", []):
        node_id = f"task:{item['id']}"
        nodes.append(
            {
                "id": node_id,
                "kind": "task",
                "name": item["title"],
                "path": "Spec/TASKS.json",
                "evidence": "proven",
            }
        )
        for req_id in item.get("requirements", []):
            edges.append({"source": node_id, "target": f"req:{req_id}", "kind": "tracks", "evidence": "proven"})

    hardware = catalog["hardware"]
    for key in ("boards", "gpios", "buses", "devices", "connectors"):
        for item in hardware.get(key, []):
            nodes.append(
                {
                    "id": f"hw:{item['id']}",
                    "kind": "hardware",
                    "name": item.get("name", item["id"]),
                    "path": "Spec/HARDWARE.json",
                    "evidence": "proven",
                }
            )

    for item in catalog["protocol"].get("commands", []):
        nodes.append(
            {
                "id": f"cmd:{item['id']}",
                "kind": "protocol",
                "name": item.get("name", item["id"]),
                "path": "Spec/PROTOCOL.json",
                "evidence": "proven",
            }
        )

    for item in catalog["dependencies"].get("repositories", []):
        nodes.append(
            {
                "id": f"repo:{item['id']}",
                "kind": "repository",
                "name": item["id"],
                "path": "Spec/DEPENDENCIES.json",
                "evidence": "proven",
            }
        )

    nodes.extend(scanned["nodes"])
    edges.extend(scanned["edges"])

    for marker in markers["implements"]:
        edges.append(
            {
                "source": f"file:{marker['path']}",
                "target": f"req:{marker['id']}",
                "kind": "implements",
                "evidence": "proven",
            }
        )
        nodes.append(
            {
                "id": f"file:{marker['path']}",
                "kind": "source_file",
                "name": marker["path"],
                "path": marker["path"],
                "evidence": "proven",
            }
        )
    for marker in markers["verifies"]:
        edges.append(
            {
                "source": f"file:{marker['path']}",
                "target": f"req:{marker['id']}",
                "kind": "verifies",
                "evidence": "proven",
            }
        )
        nodes.append(
            {
                "id": f"file:{marker['path']}",
                "kind": "source_file",
                "name": marker["path"],
                "path": marker["path"],
                "evidence": "proven",
            }
        )

    unique_nodes = _unique(nodes, "id")
    unique_nodes.sort(key=lambda item: item["id"])
    unique_edges = []
    seen_edges: set[tuple[str, str, str, str]] = set()
    for edge in edges:
        key = (edge["source"], edge["target"], edge["kind"], edge["evidence"])
        if key in seen_edges:
            continue
        seen_edges.add(key)
        unique_edges.append(edge)
    unique_edges.sort(key=lambda item: (item["source"], item["target"], item["kind"], item["evidence"]))

    proven = sum(1 for edge in unique_edges if edge["evidence"] == "proven")
    suspected = sum(1 for edge in unique_edges if edge["evidence"] == "suspected")
    return {
        "schema_version": "1.0.0",
        "generator": "Tools/build_project_graph.py",
        "project_id": catalog["project"]["project_id"],
        "nodes": unique_nodes,
        "edges": unique_edges,
        "stats": {
            "nodes": len(unique_nodes),
            "edges": len(unique_edges),
            "proven_edges": proven,
            "suspected_edges": suspected,
            "source_files": len(scanned["files"]),
        },
    }


GRAPH_HTML = """<!doctype html>
<html lang="de">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Projektgraph</title>
  <style>
    :root { color-scheme: light dark; --bg:#0f172a; --fg:#e2e8f0; --muted:#94a3b8; --card:#1e293b; --line:#334155; --proven:#38bdf8; --suspected:#f59e0b; }
    body { margin:0; font-family: system-ui, sans-serif; background:var(--bg); color:var(--fg); }
    header, main { max-width: 1180px; margin: 0 auto; padding: 24px; }
    h1 { margin: 0 0 8px; }
    p, label { color: var(--muted); }
    .stats, .filters { display:flex; gap:12px; flex-wrap:wrap; margin: 16px 0; }
    .card { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 12px 14px; }
    table { width:100%; border-collapse: collapse; }
    th, td { text-align:left; padding: 8px; border-bottom: 1px solid var(--line); vertical-align: top; }
    .proven { color: var(--proven); }
    .suspected { color: var(--suspected); }
    input, select { background: var(--card); color: var(--fg); border: 1px solid var(--line); border-radius: 6px; padding: 6px 8px; }
    canvas { width: 100%; height: 520px; background: #0b1220; border: 1px solid var(--line); border-radius: 10px; display:block; }
    .legend span { margin-right: 14px; }
  </style>
</head>
<body>
  <header>
    <h1>DK8DE Projektgraph</h1>
    <p>Automatisch erzeugt. Nachgewiesene und vermutete Abhängigkeiten sind getrennt gekennzeichnet.</p>
    <div class="stats" id="stats"></div>
    <div class="filters">
      <label>Suche <input id="query" type="search" placeholder="Knoten oder Kante"></label>
      <label>Nachweis
        <select id="evidence">
          <option value="">alle</option>
          <option value="proven">nachgewiesen</option>
          <option value="suspected">vermutet</option>
        </select>
      </label>
      <label>Ansicht
        <select id="scope">
          <option value="overview">Übersicht</option>
          <option value="all">Alles</option>
        </select>
      </label>
    </div>
    <p class="legend"><span class="proven">durchgezogen: nachgewiesen</span><span class="suspected">gestrichelt: vermutet</span></p>
    <canvas id="graph" width="1100" height="520"></canvas>
  </header>
  <main>
    <section class="card">
      <h2>Knoten</h2>
      <table>
        <thead><tr><th>ID</th><th>Art</th><th>Name</th><th>Pfad</th><th>Nachweis</th></tr></thead>
        <tbody id="nodes"></tbody>
      </table>
    </section>
    <section class="card" style="margin-top:16px">
      <h2>Kanten</h2>
      <table>
        <thead><tr><th>Von</th><th>Nach</th><th>Art</th><th>Nachweis</th></tr></thead>
        <tbody id="edges"></tbody>
      </table>
    </section>
  </main>
  <script>
    const graph = GRAPH_DATA;
    const overviewKinds = new Set(["project", "specification", "requirement", "module", "test", "task", "hardware", "protocol", "repository"]);
    const stats = document.getElementById("stats");
    stats.innerHTML = [
      ["Knoten", graph.stats.nodes],
      ["Kanten", graph.stats.edges],
      ["Nachgewiesen", graph.stats.proven_edges],
      ["Vermutet", graph.stats.suspected_edges]
    ].map(([label, value]) => `<div class="card"><strong>${value}</strong><div>${label}</div></div>`).join("");

    function matches(text, query) {
      return !query || text.toLowerCase().includes(query);
    }

    function visibleNodes() {
      const query = document.getElementById("query").value.trim().toLowerCase();
      const evidence = document.getElementById("evidence").value;
      const scope = document.getElementById("scope").value;
      return graph.nodes.filter(node => {
        if (scope === "overview" && !overviewKinds.has(node.kind)) return false;
        if (evidence && node.evidence !== evidence) return false;
        return matches(`${node.id} ${node.kind} ${node.name} ${node.path}`, query);
      });
    }

    function drawGraph(nodes) {
      const canvas = document.getElementById("graph");
      const ctx = canvas.getContext("2d");
      const width = Math.max(canvas.clientWidth, 320);
      const height = 520;
      canvas.width = width;
      canvas.height = height;
      ctx.fillStyle = "#0b1220";
      ctx.fillRect(0, 0, width, height);
      if (!nodes.length) {
        ctx.fillStyle = "#94a3b8";
        ctx.font = "14px system-ui";
        ctx.fillText("Keine Knoten für die aktuelle Filterung.", 24, 40);
        return;
      }
      const kinds = [...new Set(nodes.map(node => node.kind))];
      const positions = {};
      kinds.forEach((kind, column) => {
        const group = nodes.filter(node => node.kind === kind);
        group.forEach((node, index) => {
          const x = kinds.length === 1 ? width / 2 : 90 + (column * ((width - 180) / (kinds.length - 1)));
          const y = 36 + ((index + 1) * ((height - 72) / (group.length + 1)));
          positions[node.id] = { x, y };
        });
      });
      const ids = new Set(nodes.map(node => node.id));
      graph.edges.forEach(edge => {
        if (!ids.has(edge.source) || !ids.has(edge.target)) return;
        const from = positions[edge.source];
        const to = positions[edge.target];
        if (!from || !to) return;
        ctx.beginPath();
        ctx.strokeStyle = edge.evidence === "proven" ? "#38bdf8" : "#f59e0b";
        ctx.setLineDash(edge.evidence === "proven" ? [] : [5, 4]);
        ctx.moveTo(from.x, from.y);
        ctx.lineTo(to.x, to.y);
        ctx.stroke();
      });
      ctx.setLineDash([]);
      nodes.forEach(node => {
        const point = positions[node.id];
        ctx.beginPath();
        ctx.fillStyle = "#38bdf8";
        ctx.arc(point.x, point.y, 9, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = "#f8fafc";
        ctx.font = "13px system-ui";
        const label = node.name.slice(0, 28);
        const labelWidth = ctx.measureText(label).width;
        const labelX = point.x + 14 + labelWidth > width - 8 ? point.x - 14 - labelWidth : point.x + 14;
        ctx.fillText(label, labelX, point.y + 5);
      });
    }

    function render() {
      const query = document.getElementById("query").value.trim().toLowerCase();
      const evidence = document.getElementById("evidence").value;
      const nodes = visibleNodes();
      drawGraph(nodes);
      document.getElementById("nodes").innerHTML = nodes
        .map(node => `<tr><td>${node.id}</td><td>${node.kind}</td><td>${node.name}</td><td>${node.path}</td><td class="${node.evidence}">${node.evidence}</td></tr>`)
        .join("");
      const ids = new Set(nodes.map(node => node.id));
      document.getElementById("edges").innerHTML = graph.edges
        .filter(edge => (!evidence || edge.evidence === evidence) && ids.has(edge.source) && matches(`${edge.source} ${edge.target} ${edge.kind}`, query))
        .map(edge => `<tr><td>${edge.source}</td><td>${edge.target}</td><td>${edge.kind}</td><td class="${edge.evidence}">${edge.evidence}</td></tr>`)
        .join("");
    }
    document.getElementById("query").addEventListener("input", render);
    document.getElementById("evidence").addEventListener("change", render);
    document.getElementById("scope").addEventListener("change", render);
    window.addEventListener("resize", render);
    render();
  </script>
</body>
</html>
"""


def write_graph(root: Path, graph: dict[str, Any] | None = None) -> dict[str, Any]:
    graph = graph or build_graph(root)
    out = generated_dir(root)
    dump_json(out / "PROJECT_GRAPH.json", graph)
    html = GRAPH_HTML.replace("GRAPH_DATA", _embed_json(graph))
    write_text(out / "PROJECT_GRAPH.html", html)
    return graph


def _embed_json(data: dict[str, Any]) -> str:
    import json

    return json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Projektgraph erzeugen")
    parser.add_argument("--root", type=Path, default=None)
    args = parser.parse_args(argv)
    root = find_root(args.root)
    graph = write_graph(root)
    stats = graph["stats"]
    print(
        "Projektgraph geschrieben: "
        f"{stats['nodes']} Knoten, {stats['edges']} Kanten, "
        f"{stats['proven_edges']} nachgewiesen, {stats['suspected_edges']} vermutet."
    )
    return 0
