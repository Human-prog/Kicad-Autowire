from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, List, Optional


VALID_SIDES = {"right", "left", "up", "down"}
MAX_SPEC_BYTES = 5 * 1024 * 1024
MAX_CONNECTIONS = 10_000
MAX_PINS_PER_CONNECTION = 1_000
MAX_TEXT_LENGTH = 255
MAX_STUB_MM = 1_000.0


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


def _text(value: Any, field: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string")

    value = value.strip()

    if not value:
        raise ValueError(f"{field} must not be empty")

    if len(value) > MAX_TEXT_LENGTH:
        raise ValueError(f"{field} exceeds the {MAX_TEXT_LENGTH}-character limit")

    if any(ord(ch) < 32 and ch not in "\t" for ch in value) or any(ord(ch) == 127 for ch in value):
        raise ValueError(f"{field} contains control characters")

    return value


def _strict_bool(value: Any, field: str) -> bool:
    if isinstance(value, bool):
        return value
    raise ValueError(f"{field} must be true or false")


def _load_raw(path: Path) -> dict[str, Any]:
    if path.suffix.lower() not in {".json", ".yaml", ".yml"}:
        raise ValueError("Wiring spec must use .json, .yaml, or .yml")

    if not path.is_file():
        raise ValueError(f"Wiring spec is not a regular file: {path}")

    size = path.stat().st_size
    if size > MAX_SPEC_BYTES:
        raise ValueError(f"Wiring spec exceeds the {MAX_SPEC_BYTES // (1024 * 1024)} MiB size limit")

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

    stub_raw = defaults.get("stub_mm", 2.54)
    if isinstance(stub_raw, bool):
        raise ValueError("defaults.stub_mm must be a finite positive number")

    try:
        stub_mm = float(stub_raw)
    except (TypeError, ValueError) as exc:
        raise ValueError("defaults.stub_mm must be a finite positive number") from exc

    if not math.isfinite(stub_mm) or not 0.0 < stub_mm <= MAX_STUB_MM:
        raise ValueError(f"defaults.stub_mm must be > 0 and <= {MAX_STUB_MM:g} mm")

    add_notes_raw = defaults.get("add_notes", False)
    add_notes = _strict_bool(add_notes_raw, "defaults.add_notes")

    options = AutowireOptions(stub_mm=stub_mm, add_notes=add_notes)

    connections_raw = data.get("connections")

    if not isinstance(connections_raw, list) or not connections_raw:
        raise ValueError("Spec must include a non-empty connections list")

    if len(connections_raw) > MAX_CONNECTIONS:
        raise ValueError(f"Spec contains too many connections; maximum is {MAX_CONNECTIONS}")

    connections: List[ConnectionSpec] = []

    for i, conn in enumerate(connections_raw):
        if not isinstance(conn, dict):
            raise ValueError(f"connections[{i}] must be a mapping/object")

        net = _text(conn.get("net"), f"connections[{i}].net")

        # Net labels are written as quoted S-expressions by the parser. Do not
        # impose an ASCII-only naming grammar: legitimate KiCad names can contain
        # punctuation such as parentheses, tildes, colons, or Unicode. Control
        # characters are still rejected by _text.

        pins_raw = conn.get("pins")

        if not isinstance(pins_raw, list) or not pins_raw:
            raise ValueError(f"connections[{i}] must include non-empty pins list")

        if len(pins_raw) > MAX_PINS_PER_CONNECTION:
            raise ValueError(
                f"connections[{i}] contains too many pins; maximum is {MAX_PINS_PER_CONNECTION}"
            )

        pins: List[PinTarget] = []

        for j, p in enumerate(pins_raw):
            if not isinstance(p, dict):
                raise ValueError(f"connections[{i}].pins[{j}] must be a mapping/object")

            ref = _text(p.get("ref"), f"connections[{i}].pins[{j}].ref")
            pin = _text(p.get("pin"), f"connections[{i}].pins[{j}].pin")
            side = p.get("side")

            if side is not None:
                side = _text(side, f"connections[{i}].pins[{j}].side").lower()

                if side not in VALID_SIDES:
                    raise ValueError(
                        f"connections[{i}].pins[{j}] side must be one of {sorted(VALID_SIDES)}"
                    )

            pins.append(PinTarget(ref=ref, pin=pin, side=side))

        connections.append(ConnectionSpec(net=net, pins=pins))

    return options, connections
