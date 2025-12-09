"""
Responsibility:
Convert SaveDetector callbacks (symbol/footprint saved) into a normalized SaveEvent object and forward it to a callback.
"""
from __future__ import annotations
from typing import Optional, Callable, Literal
from dataclasses import dataclass

from pathlib import Path

from ...domain.kicad_ids import KiCadLibAndPartId
from .library_paths import get_symbol_lib_path, get_footprint_file_path

EditorType = Literal["Symbol", "Footprint"]

@dataclass(frozen=True)
class SaveEvent:
    editor_type: EditorType
    lib_name: str
    part_name: Optional[str]
    full_part_id: Optional[str]
    file_path: Path

class AutoSaveRouter:
    """
    Listen to SaveDetector events, normalize them to SaveEvent, and push each event into an injected callback.
    """
    def __init__(self, repo_root: Path, on_save_event: Callable[[SaveEvent], None], log):
        if not repo_root.is_dir():
            raise ValueError("{!r} must be a valid local directory.".format(repo_root))
        if on_save_event is None:
            raise ValueError("A method must be defined for 'on_save_event'.")
        
        self._repo_root = repo_root
        self._on_save_event = on_save_event
        self._log = log

    def handle_symbol_saved(self, lib_and_part: str) -> None:
        self._handle_saved("Symbol", lib_and_part)

    def handle_footprint_saved(self, lib_and_part: str) -> None:
        print("AutoSaveRouter.handle_footprint_saved:", repr(lib_and_part))  # DEBUG
        self._handle_saved("Footprint", lib_and_part)
    
    def _handle_saved(self, editor_type: EditorType, lib_and_part: str) -> None:
        clean_lib_and_part = lib_and_part.strip()
        if not clean_lib_and_part:
            self._log.error("AutoSaveRouter", "'lib_and_part' is empty", {})
            return
        
        try:
            obj = KiCadLibAndPartId.from_string(clean_lib_and_part)
        except ValueError as ex:
            self._log.error("AutoSaveRouter", "Unable to parse 'lib_and_part': {!r}".format(clean_lib_and_part), {"error": str(ex)})
            return


        try:
            if editor_type == "Symbol":
                path = get_symbol_lib_path(self._repo_root, obj.library)
            elif editor_type == "Footprint":
                path = get_footprint_file_path(self._repo_root, obj)
            else:
                self._log.error(
                    "AutoSaveRouter",
                    "Unknown editor_type in _handle_saved",
                    {"editor_type": editor_type},
                )
                return
        except Exception as ex:
            self._log.error(
                "AutoSaveRouter",
                "Path resolution failed.",
                {"error": str(ex), "editor_type": editor_type, "library": obj.library, "part": obj.part}
            )
            return
        if path is None or not path.exists():
            self._log.error("AutoSaveRouter",
                            "Path is None or does not exist.",
                            {"path": str(path) if path is not None else None, "full": obj.full}
            )
            return

        save_event: SaveEvent = SaveEvent(
            editor_type = editor_type,
            lib_name = obj.library,
            part_name = obj.part,
            full_part_id = obj.string,
            file_path = path
        )
        self._emit(save_event)

    def _emit(self, event: SaveEvent) -> None:
        #log event about to be emitted
        try:
            self._on_save_event(event)
        except Exception:
            return
