from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path



# --- Application ---
@dataclass(frozen=True)
class ApplicationSettings:
    run_on_startup: bool



# --- Git ---
@dataclass(frozen=True)
class GitSettings:
    enabled: bool
    auto_push_enabled: bool
    auto_pull_enabled: bool
    auto_commit_enabled: bool
    fetch_interval_ms: int
    check_commit_queue_interval_ms: int
    repository: RepositorySettings
@dataclass(frozen=True)
class RepositorySettings:
    name: str
    local_path: Path
    remote_url: str
    remote_name: str
    branch_name: str



# --- KiCad ---
@dataclass(frozen=True)
class KiCadSettings:
    enabled: bool
    editor_scanner_enabled: bool
    kicad_scanner_enabled: bool
    editor_scanner_interval_ms: int
    kicad_scanner_interval_ms: int



# --- Logger ---
@dataclass(frozen=True)
class LoggerSettings:
    enabled: bool
    error_enabled: bool
    warn_enabled: bool
    info_enabled: bool
    debug_enabled: bool



# --- OS Notifications ---
@dataclass(frozen=True)
class OsNotificationSettings:
    enabled: bool
    logger: LoggerNotificationsSettings
    git: GitNotificationsSettings
    on_initialization: bool
@dataclass(frozen=True)
class LoggerNotificationsSettings:
    enabled: bool
    error_enabled: bool
    warn_enabled: bool
    info_enabled: bool
@dataclass(frozen=True)
class GitNotificationsSettings:
    enabled: bool
    push: GitPushNotificationsSettings
    pull: GitPullNotificationsSettings
@dataclass(frozen=True)
class GitPushNotificationsSettings:
    on_success: bool
    on_failure: bool
@dataclass(frozen=True)
class GitPullNotificationsSettings:
    on_success: bool
    on_failure: bool
    on_skipped_due_to_dirty: bool



# --- UI ---
@dataclass(frozen=True)
class UiSettings:
    overlay: OverlaySettings
    tray: TraySettings
@dataclass(frozen=True)
class OverlaySettings:
    enabled: bool
    start_visible: bool
    allow_hide: bool
@dataclass(frozen=True)
class TraySettings:
    enabled: bool
    show_overlay_menu_item: bool



# --- Root Settings ---
@dataclass(frozen=True)
class Settings:
    application: ApplicationSettings
    git: GitSettings
    kicad: KiCadSettings
    logger: LoggerSettings
    os_notifications: OsNotificationSettings
    ui: UiSettings
