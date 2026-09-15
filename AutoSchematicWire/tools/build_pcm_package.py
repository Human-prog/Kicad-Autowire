from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_SOURCE = ROOT / "kicad_autowire_plugin"
CORE_SOURCE = ROOT / "kicad_autowire_core"
METADATA = ROOT / "metadata.json"
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}
EXCLUDED_NAMES = {"__pycache__", ".pytest_cache", ".egg-info", ".git"}


def copy_tree_clean(source: Path, destination: Path) -> None:
    for item in source.rglob("*"):
        relative = item.relative_to(source)
        if any(part in EXCLUDED_NAMES for part in relative.parts):
            continue
        if item.is_file() and item.suffix in EXCLUDED_SUFFIXES:
            continue
        target = destination / relative
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)


def validate_metadata(metadata_path: Path) -> dict:
    data = json.loads(metadata_path.read_text(encoding="utf-8"))
    required = {"$schema", "name", "description", "description_full", "identifier", "type", "author", "license", "resources", "versions"}
    missing = required - data.keys()
    if missing:
        raise ValueError(f"metadata.json missing required fields: {sorted(missing)}")
    if data["type"] != "plugin":
        raise ValueError("PCM package builder expects metadata type=plugin")
    if not isinstance(data["versions"], list) or not data["versions"]:
        raise ValueError("metadata.json must contain at least one version")
    version = data["versions"][0]
    for field in ("version", "status", "kicad_version"):
        if not version.get(field):
            raise ValueError(f"metadata version missing {field!r}")
    return data


def validate_archive(output: Path) -> None:
    with zipfile.ZipFile(output, "r") as archive:
        names = set(archive.namelist())
        required = {
            "metadata.json",
            "plugins/kicad_autowire_plugin/__init__.py",
            "plugins/kicad_autowire_plugin/action_plugin.py",
            "plugins/kicad_autowire_plugin/dialog.py",
            "plugins/kicad_autowire_plugin/kicad_autowire_core/__init__.py",
            "plugins/kicad_autowire_plugin/kicad_autowire_core/parser.py",
        }
        missing = required - names
        if missing:
            raise RuntimeError(f"Package validation failed; missing: {sorted(missing)}")
        forbidden = [name for name in names if any(part in EXCLUDED_NAMES for part in Path(name).parts) or Path(name).suffix in EXCLUDED_SUFFIXES]
        if forbidden:
            raise RuntimeError(f"Package contains development artifacts: {forbidden[:10]}")
        metadata = json.loads(archive.read("metadata.json").decode("utf-8"))
        package_version = metadata["versions"][0]["version"]
        if not output.name.endswith(f"-{package_version}.zip"):
            raise RuntimeError(f"Output filename {output.name!r} does not match metadata version {package_version!r}")


def build(output: Path) -> None:
    validate_metadata(METADATA)
    with tempfile.TemporaryDirectory(prefix="kicad-autowire-package-") as temp_dir:
        staging = Path(temp_dir)
        plugins = staging / "plugins" / "kicad_autowire_plugin"
        plugins.mkdir(parents=True)
        resources = staging / "resources"
        resources.mkdir(parents=True)
        copy_tree_clean(PLUGIN_SOURCE, plugins)
        copy_tree_clean(CORE_SOURCE, plugins / "kicad_autowire_core")
        shutil.copy2(METADATA, staging / "metadata.json")

        output.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for file in sorted(staging.rglob("*")):
                if file.is_file():
                    archive.write(file, file.relative_to(staging).as_posix())

    validate_archive(output)
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    print(f"Built KiCad PCM package: {output}")
    print(f"Size: {output.stat().st_size} bytes")
    print(f"SHA-256: {digest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build the KiCad AutoWire PCM plugin ZIP")
    parser.add_argument("output", type=Path, help="Output ZIP path")
    args = parser.parse_args()
    build(args.output)
