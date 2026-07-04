from __future__ import annotations

from pathlib import Path
from typing import Optional

import wx  # type: ignore[import]


class AutowireDialog(wx.Dialog):
    def __init__(self, parent, default_schematic: Optional[Path] = None):
        super().__init__(parent, title="KiCad Autowire", size=(820, 430))

        panel = wx.Panel(self)
        root_sizer = wx.BoxSizer(wx.VERTICAL)

        intro = wx.StaticText(
            panel,
            label=(
                "Generate KiCad schematic net labels from a YAML/JSON wiring file.\n"
                "This tool does not design circuits. It only applies the explicit wiring instructions you provide."
            ),
        )
        root_sizer.Add(intro, 0, wx.ALL | wx.EXPAND, 10)

        grid = wx.FlexGridSizer(rows=4, cols=3, hgap=8, vgap=8)
        grid.AddGrowableCol(1, 1)

        default_input = str(default_schematic) if default_schematic else ""

        default_output = ""
        if default_schematic:
            default_output = str(
                default_schematic.with_name(default_schematic.stem + "_autowired.kicad_sch")
            )

        default_report = ""
        if default_output:
            default_report = str(Path(default_output).with_suffix(".autowire_report.md"))

        self.schematic_ctrl = wx.TextCtrl(panel, value=default_input)
        self.wiring_ctrl = wx.TextCtrl(panel, value="")
        self.output_ctrl = wx.TextCtrl(panel, value=default_output)
        self.report_ctrl = wx.TextCtrl(panel, value=default_report)

        self._add_file_row(
            panel,
            grid,
            "Input schematic",
            self.schematic_ctrl,
            "KiCad schematic (*.kicad_sch)|*.kicad_sch|All files|*.*",
            save=False,
        )

        self._add_file_row(
            panel,
            grid,
            "Wiring spec",
            self.wiring_ctrl,
            "YAML/JSON (*.yaml;*.yml;*.json)|*.yaml;*.yml;*.json|All files|*.*",
            save=False,
        )

        self._add_file_row(
            panel,
            grid,
            "Output schematic",
            self.output_ctrl,
            "KiCad schematic (*.kicad_sch)|*.kicad_sch|All files|*.*",
            save=True,
        )

        self._add_file_row(
            panel,
            grid,
            "Report",
            self.report_ctrl,
            "Markdown (*.md)|*.md|All files|*.*",
            save=True,
        )

        root_sizer.Add(grid, 1, wx.ALL | wx.EXPAND, 10)

        options_box = wx.StaticBoxSizer(wx.VERTICAL, panel, "Options")

        self.dry_run_checkbox = wx.CheckBox(
            panel,
            label="Dry run only: validate and generate report, but do not write schematic",
        )
        options_box.Add(self.dry_run_checkbox, 0, wx.ALL, 6)

        self.replace_input_checkbox = wx.CheckBox(
            panel,
            label="After generating output, replace the input schematic after creating a backup",
        )
        options_box.Add(self.replace_input_checkbox, 0, wx.ALL, 6)

        warning = wx.StaticText(
            panel,
            label=(
                "Recommended: keep a clean source schematic and generate to a separate output file. "
                "Only replace the input schematic after checking the generated output."
            ),
        )
        options_box.Add(warning, 0, wx.ALL | wx.EXPAND, 6)

        root_sizer.Add(options_box, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 10)

        buttons = self.CreateSeparatedButtonSizer(wx.OK | wx.CANCEL)
        root_sizer.Add(buttons, 0, wx.ALL | wx.EXPAND, 10)

        panel.SetSizer(root_sizer)

    def _add_file_row(
        self,
        panel: wx.Panel,
        grid: wx.FlexGridSizer,
        label: str,
        ctrl: wx.TextCtrl,
        wildcard: str,
        save: bool,
    ) -> None:
        grid.Add(wx.StaticText(panel, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(ctrl, 1, wx.EXPAND)

        browse_button = wx.Button(panel, label="Browse")
        browse_button.Bind(
            wx.EVT_BUTTON,
            lambda event: self._browse_file(ctrl, wildcard, save),
        )
        grid.Add(browse_button, 0)

    def _browse_file(self, ctrl: wx.TextCtrl, wildcard: str, save: bool) -> None:
        style = wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT if save else wx.FD_OPEN | wx.FD_FILE_MUST_EXIST

        dialog = wx.FileDialog(
            self,
            message="Choose file",
            wildcard=wildcard,
            style=style,
        )

        try:
            if dialog.ShowModal() == wx.ID_OK:
                ctrl.SetValue(dialog.GetPath())
        finally:
            dialog.Destroy()

    def get_values(self) -> dict:
        return {
            "schematic": Path(self.schematic_ctrl.GetValue()).expanduser(),
            "wiring": Path(self.wiring_ctrl.GetValue()).expanduser(),
            "output": Path(self.output_ctrl.GetValue()).expanduser(),
            "report": Path(self.report_ctrl.GetValue()).expanduser(),
            "dry_run": bool(self.dry_run_checkbox.GetValue()),
            "replace_input": bool(self.replace_input_checkbox.GetValue()),
        }