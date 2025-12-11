# src/companion/app/main.py
from __future__ import annotations

import sys
from PySide6.QtWidgets import QApplication

# ---- infrastructure ----
from ..infrastructure.system.logger import Logger
from ..infrastructure.system.event_hub import EventHub
from ..infrastructure.ipc.kicad_detector import KiCadDetector

# ---- UI ----
from ..ui.overlay import Overlay
from ..ui.tray import Tray

# ---- domain ----
from ..domain.events import (
    EndpointAppeared,
    EndpointVanished,
    ConnectedToKiCad,
    DisconnectedFromKiCad,
    RemoteUpdatesFound,
    LocalChangesFound,
    NewLibraryDiscovered,
    FreezeToggled,
)
from .orchestrator import Orchestrator

# --- KiCad infrastructure: window scanning + save detection + routing ---
from ..infrastructure.kicad.editor_scanner import EditorScanner
from ..infrastructure.kicad.save_detector import SaveDetector
from ..infrastructure.kicad.auto_save_router import AutoSaveRouter

from ..config.loader import load_typed_settings

def _qt_bootstrap(app: QApplication) -> None:
    app.setQuitOnLastWindowClosed(False)

    # High-DPI awareness (best-effort on Windows)
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass


def main() -> int:
    settings = load_typed_settings()

    # ---- Qt bootstrap ----
    app = QApplication(sys.argv)
    _qt_bootstrap(app)

    # ---- infrastructure ----
    log = Logger(settings.logger)
    hub = EventHub()
    endpoint = KiCadDetector(hub, log, settings.kicad)

    # ---- overlay ----
    overlay = Overlay(settings.ui.overlay)

    if settings.ui.overlay.enabled and settings.ui.overlay.start_visible:
        try:
            overlay.show_overlay()
        except Exception:
            try:
                overlay.hide()
            except Exception:
                pass

    # ---- tray ----
    # IMPORTANT: ensure this matches your actual Tray.__init__ signature.
    # If Tray(app, overlay, hub) is your current definition, this is correct.
    # If it still expects (app, overlay, settings, hub), wire settings here explicitly.
    tray = None
    if settings.ui.tray.enabled:
        tray = Tray(app, overlay, hub, settings.ui.tray.show_overlay_menu_item)
    else:
        log.info(
            "Main",
            "Tray disabled via user settings",
            {}
        )

    # ---- tiny service bag for Orchestrator ----
    class ServiceBag(object):
        def __init__(self, app, log, hub, endpoint, overlay, tray):
            self.app = app
            self.log = log
            self.hub = hub
            self.endpoint = endpoint
            self.overlay = overlay
            self.tray = tray

    sv = ServiceBag(app, log, hub, endpoint, overlay, tray)
    sv.app = app
    sv.log = log
    sv.hub = hub
    sv.endpoint = endpoint
    sv.overlay = overlay
    sv.tray = tray

    # ---- orchestrator wiring ----
    orch = Orchestrator(sv, settings = settings)

    auto_save_router = AutoSaveRouter(
        repo_root = settings.git.repository.local_path,
        log = log,
        on_save_event = orch.on_save_event
    )
    save_detector = SaveDetector(
        on_symbol_saved = auto_save_router.handle_symbol_saved,
        on_footprint_saved = auto_save_router.handle_footprint_saved
    )
    editor_scanner = EditorScanner(
        log = log,
        interval = settings.kicad.editor_scanner_interval_ms / 1000.0, #ToDo: interval needs to be changed from a float to an int IN SEVERAL PLACES
        on_snapshot = save_detector.on_snapshot
    )

    hub.subscribe(EndpointAppeared, orch.on_endpoint_appeared)
    hub.subscribe(EndpointVanished, orch.on_endpoint_vanished)
    hub.subscribe(ConnectedToKiCad, orch.on_connected)
    hub.subscribe(DisconnectedFromKiCad, orch.on_disconnected)
    hub.subscribe(RemoteUpdatesFound, getattr(orch, "on_remote_updates", lambda e: None))
    hub.subscribe(LocalChangesFound, getattr(orch, "on_local_changes", lambda e: None))
    hub.subscribe(NewLibraryDiscovered, getattr(orch, "on_new_library", lambda e: None))
    hub.subscribe(FreezeToggled, orch.on_freeze_toggled)

    # Ensure dormant at boot; EndpointDetector will drive transitions.
    try:
        orch.enter_dormant()
    except Exception:
        pass
    
    # ---- run ----
    if settings.kicad.enabled:
        if settings.kicad.kicad_scanner_enabled:
            endpoint.start()
        else:
            log.info("Main", "KiCad main window scanner disabled via user settings", {})
        if settings.kicad.editor_scanner_enabled:
            editor_scanner.start()
        else:
            log.info("Main", "KiCad editor window scanner disabled via user settings", {})
    else:
        log.info("Main", "KiCad features disabled via user settings", {})
    
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
