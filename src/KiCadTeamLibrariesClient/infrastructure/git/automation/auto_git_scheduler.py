from __future__ import annotations

import queue

from .auto_commit_message import CommitMessage
from ...system.background_task import BackgroundTask
from ...system.logger import Logger

class AutoGitScheduler:
    def __init__(self, runner, log: Logger, interval: float = 1.0, on_background_task_fail = None) -> None:
        if runner is None:
            raise ValueError("'runner' must not be None")
        if log is None:
            raise ValueError("'logger' must not be None")
        
        self._runner = runner
        self._log = log
        self._queue = queue.Queue()
        self._on_background_task_fail = on_background_task_fail
        self._task = BackgroundTask(name = "AutoGitScheduler", interval = interval, tick = self._tick, log = log)

    def start(self)-> None:
        self._task.start()

    def stop(self) -> None:
        self._task.stop()

    def enqueue(self, commit_message: CommitMessage) -> None:
        if commit_message is None:
            raise ValueError("'commit_message' must not be None.")
        try:
            self._queue.put(commit_message)
        except Exception as ex:
            self._log.error("AutoGitScheduler", "Failed to enqueue 'commit_message'", {"Error": str(ex), "CommitMessageText": commit_message.text})
            raise

    def _tick(self) -> None:
        try:
            msg = self._queue.get_nowait()
        except queue.Empty:
            return
        
        try:
            self._runner.run(msg)
        except Exception as ex:
            self._log.error("AutoGitScheduler", "Failed to run runner", {"Error": str(ex), "CommitMessage": msg.text})
            if self._on_background_task_fail is not None:
                self._on_background_task_fail(msg, ex)
        finally:
            self._queue.task_done()
