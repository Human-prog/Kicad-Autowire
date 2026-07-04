from __future__ import annotations

from pathlib import Path

from kicad_autowire_core.autowire import autowire_file
from kicad_autowire_core.parser import children_named, load_schematic


def test_autowire_file_outputs_schematic_and_report(
    schematic_path: Path,
    wiring_json_path: Path,
    tmp_path: Path,
) -> None:
    output_path = tmp_path / "test_board_autowired.kicad_sch"
    report_path = tmp_path / "test_board_autowired.autowire_report.md"

    added = autowire_file(
        input_schematic=schematic_path,
        wiring_spec=wiring_json_path,
        output_schematic=output_path,
        report_path=report_path,
        dry_run=False,
    )

    assert len(added) == 4

    assert output_path.exists()
    assert report_path.exists()

    output_text = output_path.read_text(encoding="utf-8")
    report_text = report_path.read_text(encoding="utf-8")

    assert "TEST_NET" in output_text
    assert "+5V" in output_text

    assert "KiCad Autowire Report" in report_text
    assert "TEST_NET" in report_text
    assert "+5V" in report_text


def test_autowire_dry_run_does_not_write_schematic(
    schematic_path: Path,
    wiring_json_path: Path,
    tmp_path: Path,
) -> None:
    output_path = tmp_path / "dry_run_output.kicad_sch"
    report_path = tmp_path / "dry_run_report.md"

    added = autowire_file(
        input_schematic=schematic_path,
        wiring_spec=wiring_json_path,
        output_schematic=output_path,
        report_path=report_path,
        dry_run=True,
    )

    assert len(added) == 4
    assert not output_path.exists()
    assert report_path.exists()

    report_text = report_path.read_text(encoding="utf-8")
    assert "Dry run: `True`" in report_text


def test_autowired_output_can_be_parsed_again(
    schematic_path: Path,
    wiring_json_path: Path,
    tmp_path: Path,
) -> None:
    output_path = tmp_path / "roundtrip.kicad_sch"

    autowire_file(
        input_schematic=schematic_path,
        wiring_spec=wiring_json_path,
        output_schematic=output_path,
        report_path=None,
        dry_run=False,
    )

    root = load_schematic(output_path)

    wires = children_named(root, "wire")
    labels = children_named(root, "label")

    assert len(wires) == 4
    assert len(labels) == 4


def test_added_connection_coordinates_are_reasonable(
    schematic_path: Path,
    wiring_json_path: Path,
    tmp_path: Path,
) -> None:
    output_path = tmp_path / "coords.kicad_sch"

    added = autowire_file(
        input_schematic=schematic_path,
        wiring_spec=wiring_json_path,
        output_schematic=output_path,
        report_path=None,
        dry_run=False,
    )

    first = added[0]

    assert first.net == "TEST_NET"
    assert first.ref == "J1"
    assert first.requested_pin == "1"
    assert first.resolved_pin_number == "1"

    start_x, start_y = first.start_xy
    label_x, label_y = first.label_xy

    assert start_x == 10
    assert start_y == 10

    assert label_x > start_x
    assert label_y == start_y