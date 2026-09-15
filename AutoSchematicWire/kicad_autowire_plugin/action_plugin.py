from __future__ import annotations

import shutil
import traceback
from datetime import datetime
from pathlib import Path
from typing import Optional

import wx  # type: ignore[import]

try:
    import pcbnew  # type: ignore[import]
except ImportError:  # pragma: no cover
    pcbnew = None  # type: ignore[assignment]

try:
    from .kicad_autowire_core.autowire import autowire_file
except ImportError:  # source-tree development layout
    from kicad_autowire_core.autowire import autowire_file

from .dialog import AutowireDialog


def guess_current_schematic() -> Optional[Path]:
    if pcbnew is None:
        return None

    try:
        board = pcbnew.GetBoard()
        board_file = board.GetFileName()

        if not board_file:
            return None

        board_path = Path(board_file)

        if board_path.suffix == ".kicad_pcb":
            same_name_schematic = board_path.with_suffix(".kicad_sch")

            if same_name_schematic.exists():
                return same_name_schematic

            schematic_matches = list(board_path.parent.glob("*.kicad_sch"))

            if len(schematic_matches) == 1:
                return schematic_matches[0]

    except Exception:
        return None

    return None


def show_error(message: str) -> None:
    wx.MessageBox(message, "KiCad Autowire", wx.OK | wx.ICON_ERROR)


def show_info(message: str) -> None:
    wx.MessageBox(message, "KiCad Autowire", wx.OK | wx.ICON_INFORMATION)


def ask_yes_no(message: str) -> bool:
    result = wx.MessageBox(
        message,
        "KiCad Autowire",
        wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
    )
    return result == wx.YES


def make_backup_path(path: Path) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    candidate = path.with_name(f"{path.stem}.autowire_backup_{timestamp}{path.suffix}")

    counter = 1
    while candidate.exists():
        candidate = path.with_name(
            f"{path.stem}.autowire_backup_{timestamp}_{counter}{path.suffix}"
        )
        counter += 1

    return candidate


BaseActionPlugin = pcbnew.ActionPlugin if pcbnew is not None else object


class KiCadAutowirePlugin(BaseActionPlugin):
    def defaults(self):
        self.name = "KiCad Autowire"
        self.category = "Schematic Utilities"
        self.description = "Generate schematic net-label wire stubs from a YAML/JSON wiring spec"
        self.show_toolbar_button = True
        self.icon_file_name = ""

    def Run(self):
        if pcbnew is None:
            show_error("KiCad's pcbnew module is unavailable. Run this plugin from KiCad.")
            return

        parent = wx.GetActiveWindow()
        default_schematic = guess_current_schematic()
        dialog = AutowireDialog(parent, default_schematic=default_schematic)

        try:
            if dialog.ShowModal() != wx.ID_OK:
                return

            values = dialog.get_values()

            schematic_path: Path = values["schematic"]
            wiring_path: Path = values["wiring"]
            output_path: Path = values["output"]
            report_path: Path = values["report"]
            dry_run: bool = values["dry_run"]
            replace_input: bool = values["replace_input"]

            if not schematic_path.is_file():
                show_error(f"Input schematic not found:\n\n{schematic_path}")
                return

            if not wiring_path.is_file():
                show_error(f"Wiring spec not found:\n\n{wiring_path}")
                return

            if output_path.suffix.lower() != ".kicad_sch":
                show_error("The output file must use the .kicad_sch extension.")
                return

            if report_path.suffix.lower() != ".md":
                show_error("The report file must use the .md extension.")
                return

            if not dry_run and output_path.exists():
                if not ask_yes_no(f"Output file already exists:\n\n{output_path}\n\nOverwrite it?"):
                    return

            if replace_input and not dry_run:
                if output_path.resolve() == schematic_path.resolve():
                    show_error("Replacement mode requires a separate output schematic.")
                    return

                if not ask_yes_no(
                    "You selected replacement mode.\n\n"
                    "The plugin will generate the output schematic, create a unique backup of the input schematic, "
                    "then copy the generated output over the input schematic.\n\n"
                    "Continue?"
                ):
                    return

            added = autowire_file(
                input_schematic=schematic_path,
                wiring_spec=wiring_path,
                output_schematic=output_path,
                report_path=report_path,
                dry_run=dry_run,
            )

            backup_path = None

            if replace_input and not dry_run:
                backup_path = make_backup_path(schematic_path)
                shutil.copy2(schematic_path, backup_path)
                shutil.copy2(output_path, schematic_path)

            message = f"Resolved {len(added)} pin labels/stubs.\n\nReport:\n{report_path}"

            if not dry_run:
                message += f"\n\nGenerated schematic:\n{output_path}"

            if backup_path is not None:
                message += f"\n\nInput schematic was backed up to:\n{backup_path}"
                message += f"\n\nInput schematic was replaced:\n{schematic_path}"

            message += "\n\nOpen or reload the schematic in KiCad, then run ERC."
            show_info(message)

        except Exception as exc:
            details = traceback.format_exc()
            show_error(f"Autowire failed:\n\n{exc}\n\nDetails:\n{details}")

        finally:
            dialog.Destroy()


if pcbnew is not None:
    KiCadAutowirePlugin().register()
