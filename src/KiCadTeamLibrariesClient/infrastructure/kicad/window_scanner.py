from __future__ import annotations

import win32gui # type: ignore
import win32process # type: ignore
import psutil # type: ignore

import re

from dataclasses import dataclass
from typing import Optional, List, Callable, Dict

from ..system.background_task import BackgroundTask

_LIB_ID_RE = re.compile(r"([A-Za-z0-9_+\-]+:[A-Za-z0-9_+.\-]+)")

@dataclass(frozen=True)
class LocalEditorWindow:
    hwnd: int
    title: str
    editor_type: str
    kicad_part_id: Optional[str]
    is_dirty: bool

class WindowScanner:
    def __init__(self, log: Logger, interval: float = 1.0, on_snapshot: Optional[Callable[[List[LocalEditorWindow]], None]] = None) -> None:
        self._log = log
        self._interval = float(interval)
        self._on_snapshot = on_snapshot
        self._last_snapshot: Dict[int, LocalEditorWindow] = {}
        self._task = BackgroundTask(
            name = "WindowScanner",
            interval = self._interval,
            log = self._log,
            tick = self._tick
        )

    def scan_now(self) -> List[LocalEditorWindow]:
        '''
        Synchronous one-shot scan of all KiCad editor windows.
        '''

        # (hwnd, title, editor_type)
        results: List[tuple[int, str, str]] = []

        def _enum_callback(hwnd, extra):
            if not win32gui.IsWindowVisible(hwnd):
                return True
            
            try:
                title = win32gui.GetWindowText(hwnd) or ""
            except Exception:
                return True
            
            if not title.strip():
                return True
            
            if not self._is_kicad_window(hwnd):
                return True

            editor_type = self._classify_editor_type(title)
            if editor_type is None:
                return True

            #debugging
            # self._log.info(
            #     "window_scanner",
            #     "editor_window",
            #     {"hwnd": hwnd, "title": title, "editor_type": editor_type},
            # )

            results.append((hwnd, title, editor_type))
            return True
        
        win32gui.EnumWindows(_enum_callback, None)

        windows: List[LocalEditorWindow] = []
        for hwnd, title, editor_type in results:
            win = self._parse_editor_window(hwnd, title, editor_type)
            windows.append(win)

        # for w in windows:
        #     self._log.info("window_scanner", "parsed_window", {"title": w.title, "lib_id": w.kicad_part_id, "dirty": w.is_dirty})

        # self._log.info("window_scanner", "raw_window_count", {"count": len(windows)})

        return windows

    def start(self) -> None:
        self._task.start()

    def stop(self) -> None:
        self._task.stop()

    # -------------------------------------------------------------------------
    # Helpers
    # -------------------------------------------------------------------------
    def _tick(self) -> None:
        """
        BackgroundTask Tick Method
        - Run a Scan
        - Update Last Snapshot
        - Invoke Callback If There Is A Meaningful Change
        """
        snapshot = self.scan_now()

        changed = self._has_meaningful_change(snapshot)

        if not changed:
            return
        
        if self._on_snapshot is not None:
            self._on_snapshot(snapshot)

    def _has_meaningful_change(self, snapshot: List[LocalEditorWindow]) -> bool:
        """
        Compares the latest snapshot with the last snapshot.
        Returns true if a snapshot is different from the snapshot captured beforehand.
        """
        current_by_hwnd: Dict[int, LocalEditorWindow] = {}
        for w in snapshot:
            current_by_hwnd[w.hwnd] = w
        
        if set(current_by_hwnd.keys()) != set(self._last_snapshot.keys()):
            self._last_snapshot = current_by_hwnd
            return True
        
        for hwnd, win in current_by_hwnd.items():
            prev = self._last_snapshot.get(hwnd)
            if prev is None:
                self._last_snapshot = current_by_hwnd
                return True
            if (
                prev.title != win.title
                or prev.editor_type != win.editor_type
                or prev.kicad_part_id != win.kicad_part_id
                or prev.is_dirty != win.is_dirty
            ):
                self._last_snapshot = current_by_hwnd
                return True
        return False

    def _is_kicad_window(self, hwnd: int) -> bool:
        """
        Returns True if the given handle belongs to a KiCad process.
        """

        try:
            _thread_id, pid = win32process.GetWindowThreadProcessId(hwnd)
        except Exception:
            return False
        
        try:
            proc = psutil.Process(pid)
            name = (proc.name() or "").lower()
        except Exception:
            return False

        return name in ("kicad.exe", "kicad")

    def _classify_editor_type(self, title: str) -> Optional[str]:
        t = title.lower()
        if "symbol editor" in t:
            return "Symbol"
        
        if "footprint editor" in t:
            return "Footprint"
        
        return None

    def _parse_editor_window(
            self,
            hwnd: int,
            raw_title: str,
            editor_type: str
    ) -> LocalEditorWindow:
        title = raw_title.strip()
        is_dirty = False

        if title.startswith("*"):
            is_dirty = True
            title = title.lstrip("*").strip()
        
        m = _LIB_ID_RE.search(title)
        if m:
            kicad_lib_id = m.group(1)
        else:
            kicad_lib_id = None
        
        return LocalEditorWindow(
            hwnd = hwnd,
            title = title,
            editor_type = editor_type,
            kicad_part_id = kicad_lib_id,
            is_dirty = is_dirty
        )

if __name__ == "__main__":
    # Lazy import so we don't create circulars at module import time
    from ..system.logger import Logger  # adjust if your logger lives elsewhere
    import time

    log = Logger()

    def on_snapshot(windows: List[LocalEditorWindow]) -> None:
        titles = [w.title for w in windows]
        log.info(
            "window_scanner",
            "snapshot_changed",
            {
                "count": len(windows),
                "titles": titles[:3]
            }
        )

    scanner = WindowScanner(log = log, interval = 1.0, on_snapshot = on_snapshot)
    log.info("window_scanner", "harness_starting", {})
    scanner.start()

    try:
        # Keep the process alive until Ctrl + C
        while True:
            time.sleep(1.0)

    except KeyboardInterrupt:
        log.info("window_scanner", "harness_stopping", {})
    
    finally:
        scanner.stop()
