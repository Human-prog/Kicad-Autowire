# KiCad Autowire Report

Input schematic: `Examples\your_board_autowired\your_board_clean.kicad_sch`
Wiring spec: `test_wiring.yaml`
Output schematic: `Examples\your_board_autowired\test_autowired.kicad_sch`
Dry run: `False`

## Added net labels and wire stubs

| Net | Ref | Requested pin | Resolved pin | Pin xy | Label xy |
|---|---|---:|---|---|---|
| `TEST_NET` | `J1` | `1` | `1 / TD+` | `(64.77, 91.44)` | `(62.23, 91.44)` |
| `TEST_NET` | `U1` | `4` | `4 / +Vin` | `(160.02, 85.09)` | `(157.48, 85.09)` |

## Manual checks before trusting this schematic

1. Open the generated schematic copy in KiCad.
2. Run ERC.
3. Visually inspect every new net label and wire stub.
4. Confirm all power nets manually before connecting USB or LiPo power.
5. Save from KiCad once to normalize file formatting.
