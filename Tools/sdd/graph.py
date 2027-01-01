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
from .spec_sections import collect_spec_refs


def _unique(items: list[dict[str, Any]], key: str) -> list[dict[str, Any]]:
    chosen: dict[str, dict[str, Any]] = {}
    for item in items:
        value = item[key]
        current = chosen.get(value)
        if current is None or str(item.get("path", "")) < str(current.get("path", "")):
            chosen[value] = item
    return list(chosen.values())


def _hardware_group(hardware_id: str) -> str:
    if hardware_id.startswith("HW-BOARD"):
        return "board"
    if hardware_id.startswith("HW-GPIO"):
        return "gpio"
    if hardware_id.startswith("HW-BUS"):
        return "bus"
    if hardware_id.startswith("HW-SW"):
        return "switch"
    if hardware_id.startswith("HW-LED"):
        return "led"
    if hardware_id.startswith("HW-CONN"):
        return "connector"
    return "device"


def _node(
    node_id: str,
    kind: str,
    name: str,
    path: str,
    *,
    group: str,
    short: str,
    evidence: str = "proven",
    spec_refs: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    node = {
        "id": node_id,
        "kind": kind,
        "name": name,
        "path": path,
        "group": group,
        "short": short,
        "evidence": evidence,
    }
    if spec_refs:
        node["spec_refs"] = spec_refs
    return node


def _refs_from_requirements(
    requirement_ids: list[str],
    requirements: dict[str, dict[str, Any]],
) -> list[dict[str, str]]:
    refs: list[dict[str, str]] = []
    seen: set[str] = set()
    for req_id in requirement_ids:
        for ref in collect_spec_refs(requirements.get(req_id, {})):
            if ref["anchor"] in seen:
                continue
            seen.add(ref["anchor"])
            refs.append(ref)
    return refs


def _edge(source: str, target: str, kind: str, evidence: str = "proven") -> dict[str, str]:
    return {"source": source, "target": target, "kind": kind, "evidence": evidence}


def build_graph(root: Path) -> dict[str, Any]:
    catalog = load_catalog(root)
    scanned = scan_sources(root)
    markers = collect_markers(root)
    requirement_items = {
        item["id"]: item for item in catalog["requirements"].get("requirements", [])
    }
    nodes: list[dict[str, Any]] = [
        _node("project", "project", catalog["project"]["name"], "Spec/PROJECT.json", group="project", short="Projekt"),
        _node(
            "spec:html",
            "specification",
            catalog["project"]["spec_source"],
            catalog["project"]["spec_source"],
            group="specification",
            short="Spezifikation",
        ),
    ]
    edges: list[dict[str, Any]] = [_edge("project", "spec:html", "documented_by")]

    for item in catalog["requirements"].get("requirements", []):
        node_id = f"req:{item['id']}"
        prefix = item["id"].split("-", 1)[0]
        nodes.append(
            _node(
                node_id,
                "requirement",
                item["title"],
                "Spec/REQUIREMENTS.json",
                group=prefix,
                short=item["id"],
                spec_refs=collect_spec_refs(item),
            )
        )
        edges.append(_edge("spec:html", node_id, "specifies"))
        for dep in item.get("depends_on", []):
            edges.append(_edge(node_id, f"req:{dep}", "depends_on"))
        for hardware_id in item.get("hardware_refs", []):
            edges.append(_edge(node_id, f"hw:{hardware_id}", "uses_hardware"))
        for protocol_id in item.get("protocol_refs", []):
            edges.append(_edge(node_id, f"cmd:{protocol_id}", "uses_protocol"))
        for module_id in item.get("modules", []):
            edges.append(_edge(f"mod:{module_id}", node_id, "covers"))

    for item in catalog["architecture"].get("modules", []):
        node_id = f"mod:{item['id']}"
        nodes.append(
            _node(
                node_id,
                "module",
                item["name"],
                item.get("path", "Spec/ARCHITECTURE.json"),
                group=item.get("area", "module"),
                short=item["id"],
                spec_refs=collect_spec_refs(item),
            )
        )
        for dep in item.get("depends_on", []):
            edges.append(_edge(node_id, f"mod:{dep}", "depends_on"))
        for req_id in item.get("requirements", []):
            edges.append(_edge(node_id, f"req:{req_id}", "implements"))

    for item in catalog["architecture"].get("interfaces", []):
        provider = item.get("provider")
        if not provider:
            continue
        for consumer in item.get("consumers", []):
            edges.append(_edge(f"mod:{consumer}", f"mod:{provider}", "uses_interface"))

    for item in catalog["test_matrix"].get("tests", []):
        node_id = f"test:{item['id']}"
        nodes.append(
            _node(
                node_id,
                "test",
                item["title"],
                item.get("path", "Spec/TEST_MATRIX.json"),
                group="test",
                short=item["id"],
                spec_refs=collect_spec_refs(item) or _refs_from_requirements(item.get("requirements", []), requirement_items),
            )
        )
        for req_id in item.get("requirements", []):
            edges.append(_edge(node_id, f"req:{req_id}", "verifies"))

    for item in catalog["tasks"].get("tasks", []):
        node_id = f"task:{item['id']}"
        nodes.append(
            _node(
                node_id,
                "task",
                item["title"],
                "Spec/TASKS.json",
                group="task",
                short=item["id"],
                spec_refs=collect_spec_refs(item) or _refs_from_requirements(item.get("requirements", []), requirement_items),
            )
        )
        for req_id in item.get("requirements", []):
            edges.append(_edge(node_id, f"req:{req_id}", "tracks"))
        for dep in item.get("depends_on", []):
            edges.append(_edge(node_id, f"task:{dep}", "depends_on"))

    hardware = catalog["hardware"]
    for key in ("boards", "gpios", "buses", "devices", "connectors"):
        for item in hardware.get(key, []):
            nodes.append(
                _node(
                    f"hw:{item['id']}",
                    "hardware",
                    item.get("name", item["id"]),
                    "Spec/HARDWARE.json",
                    group=_hardware_group(item["id"]),
                    short=item["id"],
                    spec_refs=collect_spec_refs(item),
                )
            )
            edges.append(_edge("spec:html", f"hw:{item['id']}", "specifies"))

    for bus in hardware.get("buses", []):
        bus_id = f"hw:{bus['id']}"
        for device_id in bus.get("devices", []):
            edges.append(_edge(bus_id, f"hw:{device_id}", "connects"))
        for pin_key in ("sda", "scl", "tx", "rx"):
            pin_id = bus.get(pin_key)
            if pin_id:
                edges.append(_edge(bus_id, f"hw:{pin_id}", "uses_pin"))
        connector_id = bus.get("connector")
        if connector_id:
            edges.append(_edge(bus_id, f"hw:{connector_id}", "connects"))

    for item in catalog["protocol"].get("commands", []):
        nodes.append(
            _node(
                f"cmd:{item['id']}",
                "protocol",
                item.get("name", item["id"]),
                "Spec/PROTOCOL.json",
                group=item.get("transport", "protocol"),
                short=item["id"],
                spec_refs=collect_spec_refs(item),
            )
        )
        edges.append(_edge("spec:html", f"cmd:{item['id']}", "specifies"))

    for item in catalog["dependencies"].get("repositories", []):
        nodes.append(
            _node(
                f"repo:{item['id']}",
                "repository",
                item["id"],
                "Spec/DEPENDENCIES.json",
                group="repository",
                short=item["id"],
            )
        )
        edges.append(_edge("project", f"repo:{item['id']}", "depends_on"))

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
    node_ids = {item["id"] for item in unique_nodes}
    unique_edges = []
    seen_edges: set[tuple[str, str, str, str]] = set()
    for edge in edges:
        if edge["source"] not in node_ids or edge["target"] not in node_ids:
            continue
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
        "spec_source": catalog["project"]["spec_source"],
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


def _view_template() -> str:
    return Path(__file__).with_name("graph_view.html").read_text(encoding="utf-8")


def write_graph(root: Path, graph: dict[str, Any] | None = None) -> dict[str, Any]:
    graph = graph or build_graph(root)
    out = generated_dir(root)
    dump_json(out / "PROJECT_GRAPH.json", graph)
    html = _view_template().replace("__GRAPH_DATA__", _embed_json(graph))
    write_text(out / "PROJECT_GRAPH.html", html)
    return graph


def _embed_json(data: dict[str, Any]) -> str:
    import json

    return json.dumps(data, ensure_ascii=False, sort_keys=True).replace("<", "\\u003c")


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
