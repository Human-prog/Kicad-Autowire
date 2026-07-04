from __future__ import annotations

from pathlib import Path

from kicad_autowire_core.report import AddedConnection, write_report


def test_write_report(tmp_path: Path) -> None:
    report_path = tmp_path / "report.md"

    added = [
        AddedConnection(
            net="TEST_NET",
            ref="J1",
            requested_pin="1",
            resolved_pin_number="1",
            resolved_pin_name="1",
            start_xy=(10.0, 10.0),
            label_xy=(12.54, 10.0),
        )
    ]

    write_report(
        report_path=report_path,
        input_schematic=tmp_path / "input.kicad_sch",
        output_schematic=tmp_path / "output.kicad_sch",
        wiring_spec=tmp_path / "wiring.json",
        added=added,
        dry_run=False,
    )

    text = report_path.read_text(encoding="utf-8")

    assert "# KiCad Autowire Report" in text
    assert "TEST_NET" in text
    assert "J1" in text
    assert "Manual checks" in text