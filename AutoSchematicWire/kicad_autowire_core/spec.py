from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, List, Optional


VALID_SIDES = {"right", "left", "up", "down"}
NET_RE = re.compile(r"^[A-Za-z_+\-][A-Za-z0-9_+\-./]*$")


@dataclass(frozen=True)
class PinTarget:
    ref: str
    pin: str
    side: Optional[str] = None


@dataclass(frozen=True)
class ConnectionSpec:
    net: str
    pins: List[PinTarget]


@dataclass(frozen=True)
class AutowireOptions:
    stub_mm: float = 2.54
    add_notes: bool = False


def _load_raw(path: Path) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8")

    if path.suffix.lower() == ".json":
        data = json.loads(raw)
    else:
        try:
            import yaml  # type: ignore
        except ImportError as exc:
            raise RuntimeError("YAML requires PyYAML. Install with: pip install pyyaml") from exc

        data = yaml.safe_load(raw)

    if not isinstance(data, dict):
        raise ValueError("Wiring spec must be a mapping/object")

    return data


def load_spec(path: Path) -> tuple[AutowireOptions, List[ConnectionSpec]]:
    data = _load_raw(path)

    defaults = data.get("defaults") or {}

    if not isinstance(defaults, dict):
        raise ValueError("defaults must be a mapping/object")

    options = AutowireOptions(
        stub_mm=float(defaults.get("stub_mm", 2.54)),
        add_notes=bool(defaults.get("add_notes", False)),
    )

    connections_raw = data.get("connections")

    if not isinstance(connections_raw, list) or not connections_raw:
        raise ValueError("Spec must include a non-empty connections list")

    connections: List[ConnectionSpec] = []

    for i, conn in enumerate(connections_raw):
        if not isinstance(conn, dict):
            raise ValueError(f"connections[{i}] must be a mapping/object")

        net = str(conn.get("net", "")).strip()

        if not net:
            raise ValueError(f"connections[{i}] has empty net")

        if not NET_RE.match(net):
            raise ValueError(f"connections[{i}] has invalid/suspicious net name: {net!r}")

        pins_raw = conn.get("pins")

        if not isinstance(pins_raw, list) or not pins_raw:
            raise ValueError(f"connections[{i}] must include non-empty pins list")

        pins: List[PinTarget] = []

        for j, p in enumerate(pins_raw):
            if not isinstance(p, dict):
                raise ValueError(f"connections[{i}].pins[{j}] must be a mapping/object")

            ref = str(p.get("ref", "")).strip()
            pin = str(p.get("pin", "")).strip()
            side = p.get("side")

            if not ref or not pin:
                raise ValueError(f"connections[{i}].pins[{j}] requires ref and pin")

            if side is not None:
                side = str(side).strip().lower()

                if side not in VALID_SIDES:
                    raise ValueError(
                        f"connections[{i}].pins[{j}] side must be one of {sorted(VALID_SIDES)}"
                    )

            pins.append(PinTarget(ref=ref, pin=pin, side=side))

        connections.append(ConnectionSpec(net=net, pins=pins))

    return options, connections