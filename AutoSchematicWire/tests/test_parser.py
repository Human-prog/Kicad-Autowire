from __future__ import annotations

from pathlib import Path

import pytest

from kicad_autowire_core.parser import (
    Atom,
    children_named,
    find_symbol_instances,
    load_schematic,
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
    root = load_schematic(schematic_path)
    pin = resolve_pin(root, "J1", "1")

    assert pin.ref == "J1"
    assert pin.pin_number == "1"
    assert pin.pin_name == "1"
    assert pin.x == 10
    assert pin.y == 10


def test_resolve_pin_by_name(schematic_path: Path) -> None:
    root = load_schematic(schematic_path)
    pin = resolve_pin(root, "U1", "IN")

    assert pin.ref == "U1"
    assert pin.pin_number == "1"
    assert pin.pin_name == "IN"
    assert pin.x == 40
    assert pin.y == 10


def test_resolve_second_pin_position(schematic_path: Path) -> None:
    root = load_schematic(schematic_path)
    pin = resolve_pin(root, "J1", "2")

    assert pin.ref == "J1"
    assert pin.pin_number == "2"
    assert pin.x == 10
    assert pin.y == 12.54


def test_unknown_reference_raises(schematic_path: Path) -> None:
    root = load_schematic(schematic_path)

    with pytest.raises(KeyError, match="Unknown reference"):
        resolve_pin(root, "J999", "1")


def test_unknown_pin_raises(schematic_path: Path) -> None:
    root = load_schematic(schematic_path)

    with pytest.raises(KeyError, match="Could not find pin"):
        resolve_pin(root, "J1", "999")


def test_top_level_symbol_count(schematic_path: Path) -> None:
    root = load_schematic(schematic_path)
    top_level_symbols = children_named(root, "symbol")

    assert len(top_level_symbols) == 2