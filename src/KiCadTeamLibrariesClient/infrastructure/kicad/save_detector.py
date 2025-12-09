from __future__ import annotations

from typing import Callable, Iterable, Dict

from .window_scanner import LocalEditorWindow

SymbolSavedCallback = Callable[[str], None]
FootprintSavedCallback = Callable[[str], None]

class SaveDetector:
    """
    Detects save events for KiCad symbols and footprints based solely on WindowScanner snapshots.
    A save is inferred when a symbol or footprint editor transition from at least one dirty window to all clean windows.
    """

    def __init__(
            self,
            on_symbol_saved: SymbolSavedCallback | None = None,
            on_footprint_saved: FootprintSavedCallback | None = None,
    ) -> None:
        self._on_symbol_saved = on_symbol_saved
        self._on_footprint_saved = on_footprint_saved
        self._prev_symbol_dirty: Dict[str, bool] = {}
        self._prev_footprint_dirty: Dict[str, bool] = {}

    # def on_snapshot(self, windows: Iterable[LocalEditorWindow]) -> None:
    #     """
    #     Called by WindowScanner on each snapshot.

    #     """
    #     current_symbol_dirty: Dict[str, bool] = {}
    #     current_footprint_dirty: Dict[str, bool] = {}

    #     for w in windows:
    #         part_id = w.kicad_part_id
    #         if not part_id:
    #             continue
    #         if w.editor_type == "Symbol":
    #             was_dirty = current_symbol_dirty.get(part_id, False)
    #             current_symbol_dirty[part_id] = was_dirty or w.is_dirty
    #         elif w.editor_type == "Footprint":
    #             was_dirty = current_footprint_dirty.get(part_id, False)
    #             current_footprint_dirty[part_id] = was_dirty or w.is_dirty

    #     for part_id, was_dirty in self._prev_symbol_dirty.items():
    #         if not was_dirty:
    #             continue
    #         now_dirty = current_symbol_dirty.get(part_id, False)
    #         if was_dirty and not now_dirty:
    #             self._emit_symbol_saved(part_id)

    #     for part_id, was_dirty in self._prev_footprint_dirty.items():
    #         if not was_dirty:
    #             continue
    #         now_dirty = current_footprint_dirty.get(part_id, False)
    #         if was_dirty and not now_dirty:
    #             self._emit_footprint_saved(part_id)

    #     self._prev_symbol_dirty = current_symbol_dirty
    #     self._prev_footprint_dirty = current_footprint_dirty

    def on_snapshot(self, windows: Iterable[LocalEditorWindow]) -> None:
        """
        Called by WindowScanner on each snapshot.
        """
        windows = list(windows)

        # ---- TEMP DEBUG: show raw windows every tick ----
        print("SaveDetector.on_snapshot: windows =", len(windows))
        for w in windows:
            print(
                "  window:",
                repr(w.editor_type),
                repr(w.title),
                "lib_id=", repr(w.kicad_part_id),
                "dirty=", w.is_dirty,
            )

        current_symbol_dirty: Dict[str, bool] = {}
        current_footprint_dirty: Dict[str, bool] = {}

        # ---- Build current dirty maps ----
        for w in windows:
            part_id = w.kicad_part_id
            if not part_id:
                continue

            editor_type = (w.editor_type or "").lower()

            if editor_type == "symbol":
                was_dirty = current_symbol_dirty.get(part_id, False)
                current_symbol_dirty[part_id] = was_dirty or w.is_dirty
            elif editor_type == "footprint":
                was_dirty = current_footprint_dirty.get(part_id, False)
                current_footprint_dirty[part_id] = was_dirty or w.is_dirty

        # ---- Detect symbol saves: dirty -> clean ----
        for part_id, was_dirty in self._prev_symbol_dirty.items():
            if not was_dirty:
                continue
            now_dirty = current_symbol_dirty.get(part_id, False)
            if was_dirty and not now_dirty:
                print("SaveDetector: SYMBOL save detected for", part_id)  # DEBUG
                self._emit_symbol_saved(part_id)

        # ---- Detect footprint saves: dirty -> clean ----
        for part_id, was_dirty in self._prev_footprint_dirty.items():
            if not was_dirty:
                continue
            now_dirty = current_footprint_dirty.get(part_id, False)
            if was_dirty and not now_dirty:
                print("SaveDetector: FOOTPRINT save detected for", part_id)  # DEBUG
                self._emit_footprint_saved(part_id)

        # ---- Update previous state ----
        self._prev_symbol_dirty = current_symbol_dirty
        self._prev_footprint_dirty = current_footprint_dirty

    def _emit_symbol_saved(self, part_id: str) -> None:
        callback = self._on_symbol_saved
        if callback is None:
            return
        try:
            # TEMP: debug
            print("SaveDetector: footprint saved: ", part_id)
            callback(part_id)
        except Exception:
            # Could log here
            pass

    def _emit_footprint_saved(self, part_id: str) -> None:
        callback = self._on_footprint_saved
        if callback is None:
            return
        try:
            # TEMP: debug
            print("SaveDetector: footprint saved: ", part_id)
            callback(part_id)
        except Exception:
            # Could log here
            pass
