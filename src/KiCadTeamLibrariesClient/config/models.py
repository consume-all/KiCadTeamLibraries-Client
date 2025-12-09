from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

@dataclass(frozen=True)
class RepositorySettings:
    name: str
    local_path: Path
    remote_url: Optional[str]
    remote_name: str

@dataclass(frozen=True)
class GitSettings:
    repo_poll_interval_seconds: int
    repository: RepositorySettings

@dataclass(frozen=True)
class FeatureFlags:
    git_enabled: bool
    collab_enabled: bool
    db_enabled: bool

@dataclass(frozen=True)
class CloudEndpoints:
    live_edits_heartbeat: str


@dataclass(frozen=True)
class CloudSettings:
    enabled: bool
    base_url: str
    endpoints: CloudEndpoints

@dataclass(frozen=True)
class Settings:
    git: GitSettings
    features: FeatureFlags
    cloud: CloudSettings
