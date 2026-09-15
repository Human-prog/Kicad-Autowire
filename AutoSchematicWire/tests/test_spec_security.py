from __future__ import annotations

import json

import pytest

from kicad_autowire_core.spec import load_spec


def write_json(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")


def test_rejects_control_characters_in_net(tmp_path):
    spec = tmp_path / "bad.json"
    write_json(spec, {"connections": [{"net": "VCC\nEVIL", "pins": [{"ref": "U1", "pin": "1"}]}]})

    with pytest.raises(ValueError, match="control characters"):
        load_spec(spec)


def test_rejects_non_boolean_add_notes(tmp_path):
    spec = tmp_path / "bad.json"
    write_json(
        spec,
        {
            "defaults": {"add_notes": "false"},
            "connections": [{"net": "VCC", "pins": [{"ref": "U1", "pin": "1"}]}],
        },
    )

    with pytest.raises(ValueError, match="must be true or false"):
        load_spec(spec)


def test_rejects_non_finite_stub_length(tmp_path):
    spec = tmp_path / "bad.json"
    write_json(
        spec,
        {
            "defaults": {"stub_mm": "nan"},
            "connections": [{"net": "VCC", "pins": [{"ref": "U1", "pin": "1"}]}],
        },
    )

    with pytest.raises(ValueError, match="finite positive"):
        load_spec(spec)


def test_accepts_valid_spec(tmp_path):
    spec = tmp_path / "valid.json"
    write_json(
        spec,
        {
            "defaults": {"stub_mm": 2.54, "add_notes": False},
            "connections": [
                {
                    "net": "VCC_3V3",
                    "pins": [{"ref": "U1", "pin": "1", "side": "right"}],
                }
            ],
        },
    )

    options, connections = load_spec(spec)
    assert options.stub_mm == 2.54
    assert options.add_notes is False
    assert connections[0].net == "VCC_3V3"
