from __future__ import annotations

import queue

from .auto_commit_message import CommitMessage
from ...system.background_task import BackgroundTask
from ...system.logger import Logger
from .auto_push_runner import AutoPushRunner
from ....config.models import GitSettings

class AutoPushScheduler:
    def __init__(self, runner, logger: Logger, git_settings: GitSettings, on_background_task_fail = None) -> None:
        if not isinstance(runner, AutoPushRunner):
            raise ValueError("'runner' must be of type 'AutoPushRunner'")
        if not isinstance(git_settings, GitSettings):
            raise ValueError("'git_settings' must be of type 'GitSettings'")
        if not isinstance(logger, Logger):
            raise ValueError("'logger' must be of type 'Logger'")
        
        self._runner = runner
        self._logger = logger
        self._interval = float(git_settings.check_commit_queue_interval_ms) / 1000.0
        self._commit_queue = queue.Queue()
        self._on_background_task_fail = on_background_task_fail

        self._enabled = (git_settings.enabled and git_settings.auto_commit_enabled and git_settings.auto_push_enabled)

        self._task = BackgroundTask(name = "AutoPushScheduler", interval = self._interval, tick = self._tick, log = logger)

    def start(self)-> None:
        if self._enabled:
            self._task.start()
        else:
            try:
                self._logger.info("AutoPushScheduler", "Scheduler disabled via user settings.", {})
            except Exception:
                pass

    def stop(self) -> None:
        self._task.stop()

    def enqueue(self, commit_message: CommitMessage) -> None:
        if not isinstance(commit_message, CommitMessage):
            raise ValueError("'commit_message' must be of type 'CommitMessage'")
        if self._enabled:
            try:
                self._commit_queue.put(commit_message)
            except Exception as ex:
                self._logger.error("AutoPushScheduler", "Failed to enqueue 'commit_message'", {"Error": str(ex), "CommitMessageText": commit_message.text})
                raise
        else:
            self._logger.info("AutoPushScheduler", "Commit NOT enqueued due to user settings", {})

    def _tick(self) -> None:
        if not self._enabled: # sanity check
            return

        try:
            msg = self._commit_queue.get_nowait()
        except queue.Empty:
            return
        
        try:
            self._runner.run(msg)
        except Exception as ex:
            self._logger.error("AutoPushScheduler", "Failed to run runner", {"Error": str(ex), "CommitMessage": msg.text})
            if self._on_background_task_fail is not None:
                self._on_background_task_fail(msg, ex)
        finally:
            self._commit_queue.task_done()
