from __future__ import annotations

from ..domain.events import (
    EndpointAppeared,
    EndpointVanished,
    ConnectedToKiCad,
    DisconnectedFromKiCad,
    FreezeToggled,
)
from ..domain.git_status import GitStatus, GitState
from KiCadTeamLibrariesClient.infrastructure.git.repo_status_poller import RepoStatusPoller
from KiCadTeamLibrariesClient.config.models import Settings

from pathlib import Path

from KiCadTeamLibrariesClient.infrastructure.git.automation.auto_versioner import AutoVersioner
from KiCadTeamLibrariesClient.infrastructure.git.automation.auto_commit_message import AutoCommitMessageBuilder
from KiCadTeamLibrariesClient.infrastructure.git.automation.auto_push_scheduler import AutoPushScheduler
from KiCadTeamLibrariesClient.infrastructure.git.automation.auto_push_runner import AutoPushRunner


class Orchestrator:
    """
    Orchestrates UI state for the HUD.

    Responsibilities:
      - Listen to domain events.
      - Control overlay visibility (active vs dormant).
      - Own the repo status poller lifecycle.
      - Handle explicit HUD actions (Pull / Push).
    """

    def __init__(self, sv, settings: Settings):
        self.sv = sv
        self._connected = False      # logical "ConnectedToKiCad" state
        self._frozen = False
        self._settings = settings


        # --- auto-git pipeline setup ---
        repo_root = settings.git.repository.local_path

        self._auto_versioner = AutoVersioner(repo_root)
        self._commit_message_builder = AutoCommitMessageBuilder()

        auto_git_runner = AutoPushRunner(repo_root)

        self._auto_git_scheduler = AutoPushScheduler(
            runner = auto_git_runner,
            logger = self.sv.log,
            git_settings = settings.git,
            on_background_task_fail = self._on_auto_git_failure
        )

        try:
            self._auto_git_scheduler.start()
            self.sv.log.info("auto_git", "scheduler_started", {})
        except Exception:
            try:
                self.sv.log.error("auto_git", "scheduler_start_failed", {})
            except Exception:
                pass

        try:
            self._repo_poller = RepoStatusPoller(self.sv.log, self._settings.git, self._on_repo_status)
        except Exception:
            self._repo_poller = None
            try:
                self.sv.log.info(
                    "repo_status",
                    "poller_init_failed",
                    {"reason": "exception_during_init"},
                )
            except Exception:
                pass

    def _on_repo_status(self, status: GitStatus) -> None:
        """
        Called from RepoStatusPoller background thread.
        """
        try:
            self.sv.log.info(
                "repo_status",
                "update",
                {
                    "state": status.state.value,
                    "message": status.message
                }
            )
        except Exception:
            pass

        if self._frozen:
            return
        
        match (status.state):
            case GitState.CLEAN:
                overlay_state = "clean"
            case GitState.DIRTY | GitState.ERROR:
                overlay_state = "diverged"
            case _:
                overlay_state = "unknown"
        
        try:
            self.sv.overlay.set_repo_status(overlay_state)
        except Exception:
            pass

    def _start_repo_poller(self) -> None:
        if self._repo_poller is None:
            return
        try:
            self._repo_poller.start()
            self.sv.log.info("repo_status", "poller_started", {})
        except Exception:
            try:
                self.sv.log.info("repo_status", "poller_start_failed", {})
            except Exception:
                pass

    def _stop_repo_poller(self) -> None:
        if self._repo_poller is None:
            return
        try:
            self._repo_poller.stop()
            self.sv.log.info("repo_status", "poller_stopped", {})
        except Exception:
            pass
    # --- auto-git failure callback from scheduler ---
    def _on_auto_git_failure(self, commit_message, ex: Exception) -> None:
        """
        Called by AutoGitScheduler when a background auto-git run fails.
        Runs on the schedulers background thread
        """
        try:
            self.sv.log.error(
                "auto_git",
                "background_task_failed",
                {
                    "commit_message": getattr(commit_message, "text", "<no text>"),
                    "error": str(ex)
                }
            )
        except Exception:
            pass

    def on_save_event(self, save_event) -> None:
        """
        Called by AutoSaveRouter when a part is saved in KiCad.
        """
        try:
            mode, version = self._auto_versioner.next_for(save_event)
            commit_message = self._commit_message_builder.build(save_event, mode, version)
            self._auto_git_scheduler.enqueue(commit_message)
            try:
                self.sv.log.info(
                    "auto_git",
                    "save_event_enqueued",
                    {
                        "mode": mode,
                        "version": version,
                        "full_part_id": getattr(save_event, "full_part_id", "<unknown>"),
                        "editor_type": getattr(save_event, "editor_type", "<unknown>")
                    }
                )
            except Exception:
                pass
        except Exception as ex:
            try:
                self.sv.log.error(
                    "auto_git",
                    "on_save_event_failed",
                    {
                        "error": str(ex),
                        "full_part_id": getattr(save_event, "full_part_id", "<unknown>"),
                        "editor_type": getattr(save_event, "editor_type", "<unknown>")
                    }
                )
            except Exception:
                pass
            

    def on_endpoint_appeared(self, evt: EndpointAppeared):
        """
        KiCad endpoint detected => HUD active + start repo polling.
        """
        self.sv.log.info(
            "state",
            "endpoint_appeared",
            {"path": getattr(evt, "path", None)},
        )

        if not self._frozen:
            self.enter_active_monitoring()
            self._start_repo_poller()
        else:
            self.sv.log.info(
                "state",
                "endpoint_appeared_ignored_frozen",
                {},
            )

    def on_endpoint_vanished(self, evt: EndpointVanished):
        """
        KiCad endpoint gone => stop polling + HUD dormant.
        """
        self.sv.log.info("state", "endpoint_vanished", {})
        self._stop_repo_poller()
        self.enter_dormant()

    def on_connected(self, evt: ConnectedToKiCad):
        """
        Higher-level "connected" event (e.g., project info available).
        Repo polling is already tied to endpoint presence, so we *do not*
        start/stop poller here; we only adjust HUD content.
        """
        self._connected = True
        project_info = getattr(evt, "project_info", None)

        self.sv.log.info(
            "state",
            "connected",
            {"project_info": project_info},
        )

        if not self._frozen:
            self.sv.overlay.show_overlay(project_info)
        else:
            self.sv.log.info(
                "state",
                "connected_ignored_frozen",
                {},
            )

    def on_disconnected(self, evt: DisconnectedFromKiCad):
        """
        Logical disconnect; endpoint events will still govern polling.
        """
        self._connected = False
        self.sv.log.info("state", "disconnected", {})
        # Don't touch poller here; endpoint_vanished handles that.
        self.enter_dormant()

    def on_freeze_toggled(self, evt: FreezeToggled):
        """
        Freeze = stop reacting visually (including repo status color changes).
        """
        self._frozen = bool(evt.is_frozen)
        self.sv.log.info(
            "state",
            "freeze_toggled",
            {"is_frozen": self._frozen},
        )

        # Optional: if Overlay has show_frozen, call it.
        try:
            if hasattr(self.sv.overlay, "show_frozen"):
                self.sv.overlay.show_frozen(self._frozen)
        except Exception:
            pass

        if self._frozen:
            return

        if self._connected:
            self.enter_active_monitoring()
        else:
            self.enter_dormant()

    # ---------- states ----------

    def enter_active_monitoring(self):
        self.sv.log.info("state", "enter_active_monitoring", {})
        self.sv.overlay.show_overlay()

    def enter_dormant(self):
        self.sv.log.info("state", "enter_dormant", {})
        self.sv.overlay.hide_overlay()

    # ---------- optional graceful shutdown ----------

    def shutdown(self) -> None:
        """If you add explicit shutdown wiring in main(), call this."""
        self._stop_repo_poller()

        try:
            if hasattr(self, "_auto_git_scheduler") and isinstance(self._auto_git_scheduler, AutoPushScheduler):
                self._auto_git_scheduler.stop()
                self.sv.log.info("auto_git", "scheduler_stopped", {})
        except Exception:
            try:
                self.sv.log.error("auto_git", "scheduler_stop_failed", {})
            except Exception:
                pass
