from __future__ import annotations

import time
from pathlib import Path

from KiCadTeamLibrariesClient.infrastructure.system.logger import Logger
from KiCadTeamLibrariesClient.app.orchestrator import Orchestrator
from KiCadTeamLibrariesClient.infrastructure.kicad.auto_save_router import AutoSaveRouter


class DummyOverlay:
    def set_repo_status(self, *a, **kw): pass
    def show_overlay(self, *a, **kw): pass
    def hide_overlay(self, *a, **kw): pass
    def show_frozen(self, *a, **kw): pass


class DummyServices:
    def __init__(self, log: Logger):
        self.log = log
        self.overlay = DummyOverlay()
        self.app = None
        self.hub = None
        self.endpoint = None
        self.tray = None


def main():
    log = Logger()

    print("\n======================")
    print("   SAVE EVENT TEST")
    print("======================\n")

    services = DummyServices(log)

    orch = Orchestrator(services)
    repo_root = Path(orch._settings.git.repository.local_path)

    router = AutoSaveRouter(
        repo_root=repo_root,
        log=log,
        on_save_event=orch.on_save_event
    )

    # CHANGE THIS TO ANY REAL PART IN YOUR LIB
    test_id = "CTT_ICs:20-QFN"
    print(f"Simulating save event for: {test_id}")

    router.handle_footprint_saved(test_id)

    # Let Scheduler tick a few times
    for i in range(5):
        print(f"Waiting... {i}")
        time.sleep(1)

    print("\nShutting down orchestrator.")
    orch.shutdown()
    print("\nDone.\n")


if __name__ == "__main__":
    main()
