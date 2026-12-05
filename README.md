# KiCad AutoWire

![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)
![Status](https://img.shields.io/badge/status-early%20release-orange.svg)

Deterministic KiCad schematic automation that applies explicit wiring instructions from YAML or JSON specifications.

> **Important:** AutoWire does not design circuits or infer intended connections. It only applies the connections you explicitly specify.

## Features

- Resolve schematic pins by pin number or pin name.
- Generate short wire stubs and net labels deterministically.
- Accept YAML or JSON wiring specifications.
- Preview changes with dry-run mode.
- Generate a Markdown operation report.
- Optional replacement of the source schematic with a timestamped backup.
- Usable as a standalone Python CLI and as a KiCad Action Plugin.

## Requirements

- Python 3.10 or newer for the standalone core.
- PyYAML 6.0 or newer.
- KiCad with Python Action Plugin support for the GUI integration.

The plugin should be tested against the KiCad major versions you intend to support before distribution. KiCad's embedded Python environment is separate from a normal system Python installation.

## Installation

### Standalone CLI

From this directory:

```bash
python -m pip install .
```

Then run:

```bash
kicad-autowire path/to/input.kicad_sch path/to/wiring.yaml -o path/to/output.kicad_sch
```

Use `--dry-run` to validate and report the requested operations without writing an output schematic.

### KiCad Action Plugin

The `kicad_autowire_plugin` package contains the KiCad Action Plugin integration. Installation into KiCad's scripting plugin directory should be done using a package/release built for the supported KiCad version.

Do not copy development artifacts such as `__pycache__`, `.egg-info`, temporary KiCad project files, or backup archives into a release package.

## Wiring specification

Example YAML:

```yaml
connections:
  - pin: "U1.1"
    label: "VCC"
    side: right
  - pin: "U1.2"
    label: "GND"
    side: left
```

The exact accepted schema is defined by the parser/specification modules and the examples in `Examples/`.

## Safety and data handling

AutoWire writes a new schematic by default. The GUI's replacement mode is explicitly opt-in. Always keep the original schematic under version control or another backup system before automated modification.

The generated schematic should be opened in KiCad and checked with ERC before being treated as a finished design.

## Security

AutoWire processes local files only and never needs network access for its core function. Wiring specifications are parsed with `safe_load` (no code execution), input sizes are bounded, and output is written atomically to a separate file — the source schematic is never overwritten by default. See [SECURITY.md](SECURITY.md) for the vulnerability reporting policy.

The repository has been scanned with [gitleaks](https://github.com/gitleaks/gitleaks) and returned no secrets. Before any public release, re-run `gitleaks detect` on the working tree and keep `.gitleaksignore` up to date.

## Development

Run the test suite with:

```bash
python -m pytest
```

Keep generated files out of Git. The repository `.gitignore` excludes Python build/cache files and local KiCad state files.

## Project layout

```text
AutoSchematicWire/
├── kicad_autowire_core/      # Parser, specification handling, and generation logic
├── kicad_autowire_plugin/    # KiCad GUI/Action Plugin integration
├── tests/                    # Automated tests
├── Examples/                 # Small, reproducible example inputs/outputs
├── metadata.json             # KiCad Plugin and Content Manager metadata
├── pyproject.toml            # Python packaging configuration
└── LICENSE
```

## Limitations

This project modifies KiCad schematic S-expression files directly. KiCad file formats can evolve, so compatibility must be validated for each supported KiCad major version. Complex symbol configurations such as rotated, mirrored, multi-unit, or unusual library definitions should be covered by regression tests before a production release.

## License

MIT License. See [LICENSE](LICENSE).

## Status

**Early release / active development.** The project is being hardened for reliable distribution through KiCad's Plugin and Content Manager. Store publication should only be attempted after a tagged release has been built and validated against the current KiCad metadata schema.
