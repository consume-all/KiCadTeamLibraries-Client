"""
    This module is only compatable with Python 3.10 and up
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional
from .git_status import GitStatus, GitState

class SubsystemStatus(Enum):
    UNKNOWN = "unknown"
    OK = "ok"
    WARNING = "warning"
    ERROR = "error"

@dataclass(frozen=True)
class SystemHealth:
    git: GitStatus
    cloud: Optional[SubsystemStatus] = None
    database: Optional[SubsystemStatus] = None
    collab: Optional[SubsystemStatus] = None

def compute_overall_status(health: SystemHealth) -> SubsystemStatus:
    """
    Combine subsystem states into a single overall status.

    Rules:
        - If any subsystem is ERROR -> ERROR
        - Else if any subsystem is WARNING -> WARNING
        - Else if at least one subsystem is OK and none worse -> OK
        - Else -> UNKNOWN
    """

    statuses = []

    match health.git.state:
        case GitState.ERROR:
            statuses.append(SubsystemStatus.ERROR)
        case GitState.DIRTY:
            statuses.append(SubsystemStatus.WARNING)
        case GitState.CLEAN:
            statuses.append(SubsystemStatus.OK)
        case _:
            statuses.append(SubsystemStatus.UNKNOWN)
    
    for sub_sys in (health.cloud, health.database, health.collab):
        if sub_sys is not None:
            statuses.append(sub_sys)
    
    if not statuses:
        return SubsystemStatus.UNKNOWN
    
    if any(s is SubsystemStatus.ERROR for s in statuses):
        return SubsystemStatus.ERROR
    if any(s is SubsystemStatus.WARNING for s in statuses):
        return SubsystemStatus.WARNING
    if any(s is SubsystemStatus.OK for s in statuses):
        return SubsystemStatus.OK
    
    return SubsystemStatus.UNKNOWN
