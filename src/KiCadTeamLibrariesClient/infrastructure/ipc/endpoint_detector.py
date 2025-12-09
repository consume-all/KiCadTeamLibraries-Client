import psutil

from ...domain.events import EndpointAppeared, EndpointVanished
from ..system.background_task import BackgroundTask

class EndpointDetector:
    """
    Ultra-light KiCad presence detector for Windows.
    """

    def __init__(self, hub, log, interval: float = 1.0):
        self._hub = hub
        self._log = log
        self._interval = float(interval)

        self._is_up = False
        self._want_state = None
        self._confirm_count = 0

        # Process names we treat as "KiCad is running"
        self._name_candidates = ("kicad.exe", "kicad")

        self._task = BackgroundTask(
            name = "EndpointDetector",
            interval = float(self._interval),
            log = self._log,
            tick = self._tick
        )

    # ---------- lifecycle ----------
    def start(self):
        self._log.info("Endpoint", "Detector_Started", {})
        self._task.start()

    def stop(self):
        self._task.stop()
        self._log.info("Endpoint", "Detector_Stopped", {})

    # ---------- internals ----------
    def _tick(self):
        try:
            up_now = self._is_kicad_running()
            if self._want_state is None or self._want_state != up_now:
                # new desire, reset confirmation window
                self._want_state = up_now
                self._confirm_count = 1
            else:
                self._confirm_count += 1

            # require 2 consecutive identical readings to emit a transition
            if self._confirm_count >= 2 and self._is_up != self._want_state:
                self._is_up = self._want_state
                if self._is_up:
                    self._log.info("Endpoint", "Appeared", {"path": ""})
                    self._hub.publish(EndpointAppeared(path=""))
                else:
                    self._log.info("Endpoint", "Vanished", {})
                    self._hub.publish(EndpointVanished())

        except Exception as e:
            self._log.error("Endpoint", f"Detector_Error: {e}", {})

    def _is_kicad_running(self) -> bool:
        # Cheap scan over process names; ignore access denied.
        for p in psutil.process_iter(attrs=["name"]):
            try:
                name = (p.info.get("name") or "").lower()
            except Exception:
                continue
            if name in self._name_candidates:
                return True
        return False
