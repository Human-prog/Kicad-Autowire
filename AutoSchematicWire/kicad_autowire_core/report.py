from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

from .parser import fmt_num


@dataclass(frozen=True)
class AddedConnection:
    net: str
    ref: str
    requested_pin: str
    resolved_pin_number: str
    resolved_pin_name: str
    start_xy: Tuple[float, float]
    label_xy: Tuple[float, float]


def write_report(
    report_path: Path,
    input_schematic: Path,
    output_schematic: Path,
    wiring_spec: Path,
    added: List[AddedConnection],
    dry_run: bool,
) -> None:
    lines = [
        "# KiCad Autowire Report",
        "",
        f"Input schematic: `{input_schematic}`",
        f"Wiring spec: `{wiring_spec}`",
        f"Output schematic: `{output_schematic}`",
        f"Dry run: `{dry_run}`",
        "",
        "## Added net labels and wire stubs",
        "",
        "| Net | Ref | Requested pin | Resolved pin | Pin xy | Label xy |",
        "|---|---|---:|---|---|---|",
    ]

    for item in added:
        sx, sy = item.start_xy
        lx, ly = item.label_xy

        lines.append(
            f"| `{item.net}` | `{item.ref}` | `{item.requested_pin}` | "
            f"`{item.resolved_pin_number} / {item.resolved_pin_name}` | "
            f"`({fmt_num(sx)}, {fmt_num(sy)})` | `({fmt_num(lx)}, {fmt_num(ly)})` |"
        )

    lines += [
        "",
        "## Manual checks before trusting this schematic",
        "",
        "1. Open the generated schematic copy in KiCad.",
        "2. Run ERC.",
        "3. Visually inspect every new net label and wire stub.",
        "4. Confirm all power nets manually before connecting USB or LiPo power.",
        "5. Save from KiCad once to normalize file formatting.",
        "",
    ]

    report_path.write_text("\n".join(lines), encoding="utf-8")