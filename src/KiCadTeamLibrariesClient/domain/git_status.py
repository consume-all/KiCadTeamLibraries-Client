"""
    Defines GitState Enum
    Defines GitStatus Object
        - state: GitState
        - message: String (optional)
        - last_checked_at: dateTime
    Provide "Convenenience" Constructors (e.g. GitStatus.clean)
"""

from __future__ import annotations

from enum import Enum
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

class GitState(Enum):
    UNKNOWN = "unknown"
    CLEAN = "clean"
    DIRTY = "dirty"
    ERROR = "error"


@dataclass(frozen=True)
class GitStatus:
    state: GitState
    message: Optional[str]
    last_checked_at: datetime

    @classmethod
    def unknown(cls, message: Optional[str] = None) -> GitStatus:
        return cls(
            state=GitState.UNKNOWN,
            message = message,
            last_checked_at=datetime.now(timezone.utc)
        )
    @classmethod
    def clean(cls, message: Optional[str] = None) -> GitStatus:
        return cls(
            state=GitState.CLEAN,
            message = message,
            last_checked_at=datetime.now(timezone.utc)
        )
    @classmethod
    def dirty(cls, message: Optional[str] = None) -> GitStatus:
        return cls(
            state=GitState.DIRTY,
            message = message,
            last_checked_at=datetime.now(timezone.utc)
        )
    @classmethod
    def error(cls, message: Optional[str] = None) -> GitStatus:
        return cls(
            state=GitState.ERROR,
            message = message,
            last_checked_at=datetime.now(timezone.utc)
        )
