from __future__ import annotations

from pathlib import Path
from typing import Literal, Tuple
import re

from ...kicad.auto_save_router import SaveEvent
from ...git.version_history import get_latest_commit_msg_for_key

Mode = Literal["Added", "Modified", "Deleted"]

class AutoVersioner:
    def __init__(self, repo_root: Path) -> None:
        if not isinstance(repo_root, Path):
            repo_root = Path(repo_root)
        if not repo_root.is_dir():
            raise ValueError("Invalid repo_root: {0}".format(repo_root))
        self._repo_root = repo_root
    
    def next_for(self, event: SaveEvent) -> Tuple[Mode, str]:
        if not event.full_part_id:
            raise ValueError("'event.full_part_id' was never populated upstream.")
        if not event.editor_type:
            raise ValueError("'event.editor_type' was never populated upstream.")
        
        part_key = f"{event.editor_type}-{event.full_part_id}"

        last_msg = get_latest_commit_msg_for_key(self._repo_root, part_key)
        if last_msg is None:
            return ("Added", "V1")
        
        msg = last_msg.lstrip()

        if not msg.startswith("[Auto]"):
            raise RuntimeError(
                "Found non-[Auto] commit in history for key {0}: {1!r}".format(part_key, last_msg)
            )

        matches = re.findall(r"\[V(\d+)\]", msg)
        if not matches:
            raise RuntimeError("Last [Auto] commit for key {0} has no version token: {1!r}".format(part_key, msg))
        
        if msg.startswith("[Auto] Deleted"):
            return ("Added", "V1")

        try:
            version_number = int(matches[-1])
        except ValueError:
            raise RuntimeError("Last [Auto] commit for key {0} has invalid version token V{1!r}: {2!r}".format(part_key, matches[-1], msg))
        
        return ("Modified", "V" + str(version_number + 1))
