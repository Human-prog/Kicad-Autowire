from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


MINIMAL_KICAD_SCHEMATIC = r'''
(kicad_sch
  (version 20230121)
  (generator "kicad-autowire-tests")
  (paper "A4")

  (lib_symbols
    (symbol "Test:Conn2"
      (pin passive line
        (at 0 0 0)
        (length 2.54)
        (name "1")
        (number "1")
      )
      (pin passive line
        (at 0 2.54 0)
        (length 2.54)
        (name "2")
        (number "2")
      )
    )

    (symbol "Test:Device2"
      (pin input line
        (at 0 0 0)
        (length 2.54)
        (name "IN")
        (number "1")
      )
      (pin output line
        (at 0 2.54 0)
        (length 2.54)
        (name "OUT")
        (number "2")
      )
    )
  )

  (symbol
    (lib_id "Test:Conn2")
    (at 10 10 0)
    (unit 1)
    (property "Reference" "J1"
      (at 10 7 0)
    )
    (property "Value" "Conn2"
      (at 10 13 0)
    )
  )

  (symbol
    (lib_id "Test:Device2")
    (at 40 10 0)
    (unit 1)
    (property "Reference" "U1"
      (at 40 7 0)
    )
    (property "Value" "Device2"
      (at 40 13 0)
    )
  )
)
'''


@pytest.fixture
def schematic_path(tmp_path: Path) -> Path:
    path = tmp_path / "test_board.kicad_sch"
    path.write_text(MINIMAL_KICAD_SCHEMATIC, encoding="utf-8")
    return path


@pytest.fixture
def wiring_json_path(tmp_path: Path) -> Path:
    spec = {
        "defaults": {
            "stub_mm": 2.54,
            "add_notes": False,
        },
        "connections": [
            {
                "net": "TEST_NET",
                "pins": [
                    {"ref": "J1", "pin": "1"},
                    {"ref": "U1", "pin": "IN"},
                ],
            },
            {
                "net": "+5V",
                "pins": [
                    {"ref": "J1", "pin": "2"},
                    {"ref": "U1", "pin": "2"},
                ],
            },
        ],
    }

    path = tmp_path / "wiring.json"
    path.write_text(json.dumps(spec, indent=2), encoding="utf-8")
    return path