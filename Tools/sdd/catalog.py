"""Laden des Spec-Katalogs."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .io import load_json
from .paths import SPEC_FILES


def load_catalog(root: Path) -> dict[str, Any]:
    catalog: dict[str, Any] = {}
    for key, relative in SPEC_FILES.items():
        catalog[key] = load_json(root / relative)
    return catalog


def requirement_map(catalog: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {item["id"]: item for item in catalog["requirements"].get("requirements", [])}


def module_map(catalog: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {item["id"]: item for item in catalog["architecture"].get("modules", [])}


def hardware_ids(catalog: dict[str, Any]) -> set[str]:
    hardware = catalog["hardware"]
    ids: set[str] = set()
    for key in ("boards", "gpios", "buses", "devices", "connectors"):
        for item in hardware.get(key, []):
            if "id" in item:
                ids.add(item["id"])
    return ids


def protocol_ids(catalog: dict[str, Any]) -> set[str]:
    return {item["id"] for item in catalog["protocol"].get("commands", []) if "id" in item}
