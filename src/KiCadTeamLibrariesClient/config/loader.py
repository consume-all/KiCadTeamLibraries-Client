from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

from .models import (
    Settings,
    ApplicationSettings,
    GitSettings,
    RepositorySettings,
    KiCadSettings,
    LoggerSettings,
    LoggerNotificationsSettings,
    GitPushNotificationsSettings,
    GitPullNotificationsSettings,
    GitNotificationsSettings,
    OsNotificationSettings,
    OverlaySettings,
    TraySettings,
    UiSettings
)

_PACKAGE_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SETTINGS_PATH = _PACKAGE_ROOT / "settings.json"

def load_settings_dict(settings_path: Optional[Path] = None) -> Dict[str, Any]:
    path = settings_path or DEFAULT_SETTINGS_PATH

    if not path.is_file():
        raise RuntimeError(
            "KiCadTeamLibraries 'settings.json' not found at: {0}".format(path)
        )
    
    try:
        with path.open("r", encoding = "utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as ex:
        raise RuntimeError("Invalid JSON in 'settings.json': {0}".format(path)) from ex
    
    if not isinstance(data, dict):
        raise RuntimeError("Root of 'settings.json' must be an object/dictionary")
    
    return data

def load_typed_settings(path: Optional[Path] = None) -> Settings:
    raw = load_settings_dict(path)

    # --- application ---
    app_cfg = _get_section(raw, "application")
    application_settings = ApplicationSettings(run_on_startup = _get_bool(app_cfg, "runOnStartup", True))

    # --- git ---
    git_cfg = _get_section(raw, "git")
    repo_cfg = _get_section(git_cfg, "repository")

    local_path_str = _get_str(repo_cfg, "localPath", "")
    if not local_path_str:
        raise RuntimeError("Missing 'git.repository.localPath' in settings.json")
    
    remote_name = repo_cfg.get("remoteName")
    if not isinstance(remote_name, str) or not remote_name.strip():
        remote_name = "origin"
    else:
        remote_name = remote_name.strip()

    branch_name = repo_cfg.get("branchName")
    if not isinstance(branch_name, str) or not branch_name.strip():
        branch_name = "main"
    else:
        branch_name = branch_name.strip()
    
    repository_settings = RepositorySettings(
        name = _get_str(repo_cfg, "name", ""),
        local_path = _resolve_repository_local_path(local_path_str),
        remote_url = _get_str(repo_cfg, "remoteUrl", ""),
        remote_name = remote_name,
        branch_name = branch_name
    )

    git_settings = GitSettings(
        enabled = _get_bool(git_cfg, "enabled", True),
        auto_push_enabled = _get_bool(git_cfg, "autoPushEnabled", True),
        auto_pull_enabled = _get_bool(git_cfg, "autoPullEnabled", True),
        auto_commit_enabled = _get_bool(git_cfg, "autoCommitEnabled", True),
        fetch_interval_ms = _get_int(git_cfg, "fetchIntervalMs", 10000),
        check_commit_queue_interval_ms = _get_int(git_cfg, "checkCommitQueueIntervalMs", 1000),
        repository = repository_settings
    )

    # --- KiCad ---
    kicad_cfg = _get_section(raw, "kiCad")
    kicad_settings = KiCadSettings(
        enabled = _get_bool(kicad_cfg, "enabled", True),
        editor_scanner_enabled = _get_bool(kicad_cfg, "editorScannerEnabled", True),
        kicad_scanner_enabled = _get_bool(kicad_cfg, "kiCadScannerEnabled", True),
        editor_scanner_interval_ms = _get_int(kicad_cfg, "editorScannerIntervalMs", 1000),
        kicad_scanner_interval_ms = _get_int(kicad_cfg, "kiCadScannerIntervalMs", 1000)
    )

    # --- Logger ---
    logger_cfg = _get_section(raw, "logger")
    logger_settings = LoggerSettings(
        enabled = _get_bool(logger_cfg, "enabled", True),
        error_enabled = _get_bool(logger_cfg, "errorEnabled", True),
        warn_enabled = _get_bool(logger_cfg, "warnEnabled", True),
        info_enabled = _get_bool(logger_cfg, "infoEnabled", True),
        debug_enabled = _get_bool(logger_cfg, "debugEnabled", True)
    )

    # --- OS Notifications ---
    osn_cfg = _get_section(raw, "osNotifications")
    osn_logger_cfg = _get_section(osn_cfg, "logger")
    osn_git_cfg = _get_section(osn_cfg, "git")
    osn_git_push_cfg = _get_section(osn_git_cfg, "push")
    osn_git_pull_cfg = _get_section(osn_git_cfg, "pull")
    osn_logger_settings = LoggerNotificationsSettings(
        enabled = _get_bool(osn_logger_cfg, "enabled", True),
        error_enabled = _get_bool(osn_logger_cfg, "errorEnabled", True),
        warn_enabled = _get_bool(osn_logger_cfg, "warnEnabled", True),
        info_enabled = _get_bool(osn_logger_cfg, "infoEnabled", True)
    )
    git_push_notifications_settings = GitPushNotificationsSettings(
        on_success = _get_bool(osn_git_push_cfg, "onSuccess", True),
        on_failure = _get_bool(osn_git_push_cfg, "onFailure", True)
    )
    git_pull_notifications_settings = GitPullNotificationsSettings(
        on_success = _get_bool(osn_git_pull_cfg, "onSuccess", True),
        on_failure = _get_bool(osn_git_pull_cfg, "onFailure", True),
        on_skipped_due_to_dirty = _get_bool(osn_git_pull_cfg, "onSkippedDueToDirty", True)
    )
    git_notifications_settings = GitNotificationsSettings(
        enabled = _get_bool(osn_git_cfg, "enabled", True),
        push = git_push_notifications_settings,
        pull = git_pull_notifications_settings,
    )
    os_notifications_settings = OsNotificationSettings(
        enabled = _get_bool(osn_cfg, "enabled", True),
        logger = osn_logger_settings,
        git = git_notifications_settings,
        on_initialization = _get_bool(osn_cfg, "onInitialization", True)
    )

    # --- UI ---
    ui_cfg = _get_section(raw, "ui")
    overlay_cfg = _get_section(ui_cfg, "overlay")
    tray_cfg = _get_section(ui_cfg, "tray")
    overlay_settings = OverlaySettings(
        enabled = _get_bool(overlay_cfg, "enabled", True),
        start_visible = _get_bool(overlay_cfg, "startVisible", True),
        allow_hide = _get_bool(overlay_cfg, "allowHide", True)
    )
    tray_settings = TraySettings(
        enabled = _get_bool(tray_cfg, "enabled", True),
        show_overlay_menu_item = _get_bool(tray_cfg, "showOverlayMenuItem", True)
    )
    ui_settings = UiSettings(
        overlay = overlay_settings,
        tray = tray_settings
    )

    # --- Root ---
    return Settings(
        application = application_settings,
        git = git_settings,
        kicad = kicad_settings,
        logger = logger_settings,
        os_notifications = os_notifications_settings,
        ui = ui_settings
    )



# --- helpers ---
def _get_section(root: Dict[str, Any], key:str) -> Dict[str, Any]:
    value = root.get(key) or {}
    if not isinstance(value, dict):
        return {}
    return value

def _get_bool(section: Dict[str, Any], key: str, default: bool) -> bool:
    value = section.get(key)
    if isinstance(value, bool):
        return value
    elif isinstance(value, (int, float)):
        return bool(value)
    elif isinstance(value, str):
        value = value.lower()
        if value == "true":
            return True
        elif value == "false":
            return False
    return default

def _get_int(section: Dict[str, Any], key: str, default: int) -> int:
    value = section.get(key)
    if isinstance(value, int):
        return value
    elif isinstance(value, str):
        try:
            return int(value)
        except Exception as ex:
            raise RuntimeError("Failed to parse integer from string: {0}\r\n{1}".format(value, ex))
    elif isinstance(value, float):
        return int(value)
    return default

def _get_str(section: Dict[str, Any], key: str, default: str) -> str:
    value = section.get(key)
    if isinstance(value, str):
        return value
    else:
        return default

def _resolve_repository_local_path(path_str: str) -> Path:
    if not path_str:
        raise RuntimeError("'path_str' must be a non-empty string")
    path = Path(path_str)
    if path.is_absolute():
        return path
    
    # DEFAULT_SETTINGS_PATH -> .../ProjectRoot/src/KiCadTeamLibrariesClient/settings.json
    project_root = DEFAULT_SETTINGS_PATH.parent.parent.parent
    return project_root / path
