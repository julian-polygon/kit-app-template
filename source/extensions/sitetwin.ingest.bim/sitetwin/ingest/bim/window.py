"""BIM Convert window: pick a BIM/CAD file and trigger a conversion."""

import asyncio
import inspect
import os
from typing import Any, Callable, Optional

import carb
import omni.ui as ui
from omni.kit.window.filepicker import FilePickerDialog

WINDOW_TITLE = "BIM Convert"

# Formats the HOOPS converter handles that matter for BIM ingest.
BIM_EXTENSIONS = (".ifc", ".ifczip", ".rvt", ".rfa", ".dwg", ".dxf", ".dgn", ".step", ".stp")


class BimConvertWindow(ui.Window):
    """A file path field with Browse… and a Convert button.

    on_convert(path) is called with the selected file when Convert is clicked.
    It may be sync or async; its return value (e.g. the output URL) is shown in
    the status line. Convert stays disabled while a conversion is running.
    """

    def __init__(
        self,
        on_convert: Optional[Callable[[str], Any]] = None,
        title: str = WINDOW_TITLE,
        **kwargs,
    ):
        kwargs.setdefault("width", 480)
        kwargs.setdefault("height", 130)
        super().__init__(title, **kwargs)
        self._on_convert = on_convert
        self._busy = False
        self._task: Optional[asyncio.Future] = None
        self._picker: Optional[FilePickerDialog] = None
        self._path_model = ui.SimpleStringModel("")
        self._path_sub = self._path_model.subscribe_value_changed_fn(lambda _m: self._update_state())
        self._convert_button: Optional[ui.Button] = None
        self._status: Optional[ui.Label] = None
        self.frame.set_build_fn(self._build)

    # --- UI ---------------------------------------------------------------
    def _build(self):
        with ui.VStack(spacing=6, height=0):
            with ui.HStack(spacing=4, height=22):
                ui.Label("File", width=40)
                ui.StringField(self._path_model)
                ui.Button("Browse…", width=70, clicked_fn=self._show_picker)
            self._convert_button = ui.Button("Convert", height=26, clicked_fn=self._convert)
            self._status = ui.Label("", word_wrap=True)
        self._update_state()

    def _update_state(self):
        path = self._path_model.as_string.strip()
        if self._convert_button:
            self._convert_button.enabled = not self._busy and path.lower().endswith(BIM_EXTENSIONS)

    def _set_status(self, text: str):
        if self._status:
            self._status.text = text

    # --- File picker -------------------------------------------------------
    def _show_picker(self):
        if self._picker is None:
            self._picker = FilePickerDialog(
                "Select BIM File",
                apply_button_label="Select",
                click_apply_handler=self._on_file_picked,
                click_cancel_handler=lambda *_: self._picker.hide(),
                item_filter_fn=self._filter_item,
            )
        self._picker.show()

    @staticmethod
    def _filter_item(item) -> bool:
        if not item or item.is_folder:
            return True
        return item.path.lower().endswith(BIM_EXTENSIONS)

    def _on_file_picked(self, file_name: str, dir_name: str):
        self._picker.hide()
        if file_name:
            sep = "" if dir_name.endswith(("/", "\\")) else "/"
            self._path_model.set_value(f"{dir_name}{sep}{file_name}")
            self._set_status("")

    # --- Convert -----------------------------------------------------------
    def _convert(self):
        path = self._path_model.as_string.strip()
        if not path or self._busy:
            return
        if self._on_convert is None:
            carb.log_warn(f"[sitetwin.ingest.bim] No converter wired up; would convert {path}")
            self._set_status("No converter configured.")
            return
        self._task = asyncio.ensure_future(self._run_convert(path))

    async def _run_convert(self, path: str):
        self._busy = True
        self._update_state()
        self._set_status(f"Converting {os.path.basename(path)}…")
        try:
            result = self._on_convert(path)
            if inspect.isawaitable(result):
                result = await result
            self._set_status(f"Done: {result}" if result else "Done.")
        except asyncio.CancelledError:
            raise
        except Exception as e:  # surface failures in the window, not just the log
            carb.log_error(f"[sitetwin.ingest.bim] Conversion failed for {path}: {e}")
            self._set_status(f"Failed: {e}")
        finally:
            self._busy = False
            self._task = None
            self._update_state()

    # --- Cleanup -----------------------------------------------------------
    def destroy(self):
        if self._task:
            self._task.cancel()
            self._task = None
        if self._picker:
            self._picker.destroy()
            self._picker = None
        self._path_sub = None
        self._convert_button = None
        self._status = None
        super().destroy()
