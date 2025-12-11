import threading
from typing import Callable, Optional

#ToDo: Change interval from float to int (from seconds to milliseconds) and update related code
class BackgroundTask:
    def __init__(self, name: str, interval: float, log, tick: Callable[[], None]):
        self._name = name
        self._interval = float(interval)
        self._join_timeout = 2.0
        self._log = log
        self._tick = tick
        self._t: Optional[threading.Thread] = None
        self._stop = threading.Event()

    def start(self) -> None:
        if self._t and self._t.is_alive():
            return
        self._stop.clear()
        self._t = threading.Thread(target=self._run, name=self._name, daemon=True)
        self._t.start()
        self._log.info("Background Task", "Started", {"name": self._name, "interval": self._interval})
    
    def stop(self) -> None:
        self._stop.set()
        if self._t is not None:
            self._t.join(timeout=self._join_timeout)
        self._t = None
        self._log.info("Background Task", "Stopped", {"name": self._name})

    def _run(self) -> None:
        while not self._stop.is_set():

            try:
                self._tick()
            except Exception as e:
                self._log.error("Background Task", "Tick Error", {"name" : self._name, "error" : str(e)})

            self._stop.wait(self._interval)
