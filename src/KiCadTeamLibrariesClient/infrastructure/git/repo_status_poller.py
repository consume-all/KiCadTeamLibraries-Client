from __future__ import annotations

from typing import Callable

from .remote_checker import check_remote_status
from ...domain.git_status import GitStatus
from ..system.background_task import BackgroundTask
from ...config.models import GitSettings
from ..system.logger import Logger

class RepoStatusPoller(object):
    """
    Periodically runs `...remote_checker.check_remote_status`
    and reports a GitStatus snapshot via a callback.
    """

    def __init__(self, log: Logger, git_settings: GitSettings, on_status: Callable[[GitStatus], None]) -> None:
        if not callable(GitStatus):
            raise ValueError("'on_status' must be callable and accept an object of type 'GitStatus' as an argument")

        self._on_status = on_status
        self._log = log
        self._interval = float(git_settings.fetch_interval_ms) / 1000 # milliseconds --> seconds
        self._task = BackgroundTask(
            name = "RepoStatusPoller",
            interval = self._interval,
            log = self._log,
            tick = self._tick
        )

    # ---------- lifecycle ----------

    def start(self) -> None:
        self._safe_report(GitStatus.unknown("Repo status not checked yet."))
        self._log.info("RepoStatusPoller", "RepoStatusPoller_Started", {})
        self._task.start()

    def stop(self) -> None:
        self._task.stop()
        self._log.info("RepoStatusPoller", "RepoStatusPoller_Stopped", {})

    # ---------- internals ----------

    def _tick(self) -> None:
        status = self._check_once()
        self._safe_report(status)

    def _safe_report(self, status: GitStatus) -> None:
        """Invoke the callback; swallow any exceptions."""
        try:
            self._on_status(status)
        except Exception:
            # Consumer issues must not kill this thread.
            pass

    def _check_once(self) -> GitStatus:
        """
        Invoke remote_checker.check_remote_status and return its GitStatus.

        Any unexpected exceptions are mapped to GitStatus.error so that
        the poller never crashes its thread.
        """
        try:
            return check_remote_status()
        except Exception as ex:
            return GitStatus.error("Git status check failed: {}".format(ex))
