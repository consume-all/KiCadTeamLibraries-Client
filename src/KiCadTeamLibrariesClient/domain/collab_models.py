from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from datetime import datetime
from typing import List, Optional

class LockState(Enum):
    UNKNOWN = "unknown"
    FREE = "free"
    HELD_BY_ME = "held_by_me"
    HELD_BY_OTHER = "held_by_other"

@dataclass(frozen=True)
class UserIdentity:
    user_name: str
    machine_alias: str

@dataclass(frozen=True)
class EditSession:
    kicad_lib_id: str
    editor_type: str
    user: UserIdentity
    is_dirty: bool
    window_title_raw: Optional[str] = None
    started_at: Optional[datetime] = None
    last_heartbeat_at: Optional[datetime] = None

@dataclass(frozen=True)
class PartCollabSnapshot:
    kicad_lib_id: str
    lock_state: LockState
    sessions: List[EditSession]
