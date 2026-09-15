from __future__ import annotations

import argparse
import math
import os
import tempfile
from pathlib import Path
from typing import List

from .parser import (
    SExpr,
    load_schematic,
    make_label,
    make_text_note,
    make_wire,
    resolve_pin,
    save_schematic,
)
from .report import AddedConnection, write_report
from .spec import AutowireOptions, ConnectionSpec, load_spec


SIDE_TO_ANGLE = {
    "right": 0.0,
    "down": 90.0,
    "left": 180.0,
    "up": 270.0,
}
MAX_SCHEMATIC_BYTES = 100 * 1024 * 1024


def angle_to_vec(degrees: float) -> tuple[float, float]:
    rad = math.radians(degrees)
    return math.cos(rad), math.sin(rad)


def label_rotation_for_angle(degrees: float) -> float:
    deg = degrees % 360
    return 90.0 if deg in (90.0, 270.0) else 0.0


def find_schematic_item_insert_index(root: List[SExpr]) -> int:
    metadata_heads = {
        "sheet_instances",
        "symbol_instances",
        "embedded_fonts",
    }

    for index, child in enumerate(root):
        if not isinstance(child, list):
            continue

        if not child:
            continue

        head = child[0]

        if hasattr(head, "value") and head.value in metadata_heads:
            return index

    return len(root)


def apply_autowire_to_root(
    root: List[SExpr],
    options: AutowireOptions,
    connections: List[ConnectionSpec],
    dry_run: bool = False,
) -> List[AddedConnection]:
    added: List[AddedConnection] = []
    new_items: List[SExpr] = []

    for conn in connections:
        for target in conn.pins:
            resolved = resolve_pin(root, target.ref, target.pin)

            if target.side is not None:
                angle = SIDE_TO_ANGLE[target.side]
            else:
                angle = resolved.angle

            vx, vy = angle_to_vec(angle)

            x1, y1 = resolved.x, resolved.y
            x2, y2 = x1 + vx * options.stub_mm, y1 + vy * options.stub_mm

            added.append(
                AddedConnection(
                    net=conn.net,
                    ref=target.ref,
                    requested_pin=target.pin,
                    resolved_pin_number=resolved.pin_number,
                    resolved_pin_name=resolved.pin_name,
                    start_xy=(x1, y1),
                    label_xy=(x2, y2),
                )
            )

            if not dry_run:
                new_items.append(make_wire(x1, y1, x2, y2))
                new_items.append(make_label(conn.net, x2, y2, label_rotation_for_angle(angle)))

                if options.add_notes:
                    new_items.append(
                        make_text_note(
                            f"{target.ref}.{target.pin} -> {conn.net}",
                            x2,
                            y2 + 1.5,
                        )
                    )

    if not dry_run and new_items:
        insert_index = find_schematic_item_insert_index(root)
        root[insert_index:insert_index] = new_items

    return added


def _validate_schematic_path(path: Path) -> None:
    if path.suffix.lower() != ".kicad_sch":
        raise ValueError(f"Expected a .kicad_sch file: {path}")
    if not path.is_file():
        raise FileNotFoundError(f"Input schematic not found: {path}")
    if path.stat().st_size > MAX_SCHEMATIC_BYTES:
        raise ValueError("Input schematic exceeds the 100 MiB safety limit")


def _atomic_save_schematic(path: Path, root: List[SExpr]) -> None:
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)

    fd, temp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=path.parent,
        text=True,
    )

    try:
        os.close(fd)
        temp_path = Path(temp_name)
        save_schematic(temp_path, root)
        os.replace(temp_path, path)
    except Exception:
        try:
            Path(temp_name).unlink(missing_ok=True)
        except OSError:
            pass
        raise


def autowire_file(
    input_schematic: Path,
    wiring_spec: Path,
    output_schematic: Path,
    report_path: Path | None = None,
    dry_run: bool = False,
) -> List[AddedConnection]:
    input_schematic = Path(input_schematic).expanduser()
    wiring_spec = Path(wiring_spec).expanduser()
    output_schematic = Path(output_schematic).expanduser()

    _validate_schematic_path(input_schematic)
    options, connections = load_spec(wiring_spec)
    root = load_schematic(input_schematic)

    if output_schematic.resolve() == input_schematic.resolve() and not dry_run:
        raise ValueError(
            "Output schematic must differ from the input schematic; use the plugin's "
            "explicit replacement mode when intentionally replacing the source."
        )

    added = apply_autowire_to_root(root, options, connections, dry_run=dry_run)

    if not dry_run:
        _atomic_save_schematic(output_schematic, root)

    if report_path:
        write_report(report_path, input_schematic, output_schematic, wiring_spec, added, dry_run)

    return added


def main() -> int:
    parser = argparse.ArgumentParser(description="Deterministic KiCad schematic net-label autowirer")
    parser.add_argument("schematic", type=Path, help="Input .kicad_sch")
    parser.add_argument("wiring", type=Path, help="Wiring .yaml/.yml/.json")
    parser.add_argument("-o", "--output", type=Path, help="Output .kicad_sch")
    parser.add_argument("--report", type=Path, help="Output Markdown report")
    parser.add_argument("--dry-run", action="store_true")

    args = parser.parse_args()

    output = args.output or args.schematic.with_name(args.schematic.stem + "_autowired.kicad_sch")
    report = args.report or output.with_suffix(".autowire_report.md")

    added = autowire_file(args.schematic, args.wiring, output, report, dry_run=args.dry_run)

    print(f"Resolved {len(added)} pins")

    if not args.dry_run:
        print(f"Wrote schematic: {output}")

    print(f"Wrote report:    {report}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
