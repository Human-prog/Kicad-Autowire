from __future__ import annotations

import json
from pathlib import Path

import pytest

from kicad_autowire_core.spec import load_spec


def test_load_json_spec(wiring_json_path: Path) -> None:
    options, connections = load_spec(wiring_json_path)

    assert options.stub_mm == 2.54
    assert options.add_notes is False

    assert len(connections) == 2

    assert connections[0].net == "TEST_NET"
    assert connections[0].pins[0].ref == "J1"
    assert connections[0].pins[0].pin == "1"
    assert connections[0].pins[1].ref == "U1"
    assert connections[0].pins[1].pin == "IN"

    assert connections[1].net == "+5V"


def test_rejects_missing_connections(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"defaults": {"stub_mm": 2.54}}), encoding="utf-8")

    with pytest.raises(ValueError, match="connections"):
        load_spec(path)


def test_rejects_empty_net(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text(
        json.dumps(
            {
                "connections": [
                    {
                        "net": "",
                        "pins": [{"ref": "J1", "pin": "1"}],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="empty net"):
        load_spec(path)


def test_rejects_invalid_side(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text(
        json.dumps(
            {
                "connections": [
                    {
                        "net": "NET1",
                        "pins": [
                            {
                                "ref": "J1",
                                "pin": "1",
                                "side": "diagonal",
                            }
                        ],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="side"):
        load_spec(path)


def test_accepts_valid_side(tmp_path: Path) -> None:
    path = tmp_path / "good.json"
    path.write_text(
        json.dumps(
            {
                "connections": [
                    {
                        "net": "NET1",
                        "pins": [
                            {
                                "ref": "J1",
                                "pin": "1",
                                "side": "right",
                            }
                        ],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    _, connections = load_spec(path)

    assert connections[0].pins[0].side == "right"