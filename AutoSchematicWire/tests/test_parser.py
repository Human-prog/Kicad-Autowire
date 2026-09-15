from __future__ import annotations

from pathlib import Path

import pytest

from kicad_autowire_core.parser import (
    Atom,
    children_named,
    find_symbol_instances,
    load_schematic,
    parse_sexpr,
    resolve_pin,
)


def test_load_schematic_root(schematic_path: Path) -> None:
    root = load_schematic(schematic_path)
    assert isinstance(root, list)
    assert isinstance(root[0], Atom)
    assert root[0].value == "kicad_sch"


def test_find_symbol_instances(schematic_path: Path) -> None:
    root = load_schematic(schematic_path)
    symbols = find_symbol_instances(root)
    assert "J1" in symbols
    assert "U1" in symbols
    assert symbols["J1"].lib_id == "Test:Conn2"
    assert symbols["U1"].lib_id == "Test:Device2"


def test_resolve_pin_by_number(schematic_path: Path) -> None:
    pin = resolve_pin(load_schematic(schematic_path), "J1", "1")
    assert pin.pin_number == "1"
    assert pin.x == 10
    assert pin.y == 10


def test_resolve_pin_by_name(schematic_path: Path) -> None:
    pin = resolve_pin(load_schematic(schematic_path), "U1", "IN")
    assert pin.pin_number == "1"
    assert pin.pin_name == "IN"
    assert pin.x == 40
    assert pin.y == 10


def test_resolve_second_pin_position(schematic_path: Path) -> None:
    pin = resolve_pin(load_schematic(schematic_path), "J1", "2")
    assert pin.x == 10
    assert pin.y == 12.54


def test_unknown_reference_raises(schematic_path: Path) -> None:
    with pytest.raises(KeyError, match="Unknown reference"):
        resolve_pin(load_schematic(schematic_path), "J999", "1")


def test_unknown_pin_raises(schematic_path: Path) -> None:
    with pytest.raises(KeyError, match="Could not find pin"):
        resolve_pin(load_schematic(schematic_path), "J1", "999")


def test_top_level_symbol_count(schematic_path: Path) -> None:
    assert len(children_named(load_schematic(schematic_path), "symbol")) == 2


def test_parser_rejects_unbalanced_input() -> None:
    with pytest.raises(ValueError, match="Unbalanced"):
        parse_sexpr("(kicad_sch (version 1)")


def test_parser_rejects_multiple_roots() -> None:
    with pytest.raises(ValueError, match="Multiple top-level"):
        parse_sexpr("(a)(b)")


def test_parser_rejects_excessive_nesting() -> None:
    with pytest.raises(ValueError, match="nesting"):
        parse_sexpr("(" * 257 + "x" + ")" * 257)


def test_quoted_unicode_and_escapes_round_trip() -> None:
    source = '(text "Café 日本 \\"quoted\\" \\\\path")'
    root = parse_sexpr(source)
    assert isinstance(root, list)
    assert root[1].value == 'Café 日本 "quoted" \\path'


def test_unknown_escape_is_preserved() -> None:
    root = parse_sexpr('(text "value\\nnext")')
    assert root[1].value == r"value\nnext"


def test_duplicate_reference_is_rejected(schematic_path: Path) -> None:
    source = schematic_path.read_text(encoding="utf-8")
    source = source.replace('(at 40 10 0)', '(at 10 20 0)').replace('"U1"', '"J1"')
    schematic_path.write_text(source, encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate symbol reference"):
        find_symbol_instances(load_schematic(schematic_path))


def test_rotated_pin_is_transformed(schematic_path: Path) -> None:
    source = schematic_path.read_text(encoding="utf-8").replace('(at 10 10 0)', '(at 10 10 90)', 1)
    schematic_path.write_text(source, encoding="utf-8")
    pin = resolve_pin(load_schematic(schematic_path), "J1", "2")
    assert pin.x == pytest.approx(7.46)
    assert pin.y == pytest.approx(10.0)


def test_unit_filter_prevents_cross_unit_resolution(schematic_path: Path) -> None:
    source = schematic_path.read_text(encoding="utf-8")
    source = source.replace('(symbol "Test:Conn2"', '(symbol "Test:Conn2"\n      (pin passive line (at 5 0 0) (length 2.54) (name "A") (number "1") (unit 2))', 1)
    schematic_path.write_text(source, encoding="utf-8")
    pin = resolve_pin(load_schematic(schematic_path), "J1", "1")
    assert pin.x == 10
    assert pin.y == 10
