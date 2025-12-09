from __future__ import annotations

from dataclasses import dataclass

from ...kicad.auto_save_router import SaveEvent
from .auto_versioner import Mode

@dataclass(frozen=True)
class CommitMessage:
    mode: Mode
    kind: str
    full_part_id: str
    version: str
    
    @property
    def text(self) -> str:
        return "[Auto] {0} {1}-{2} [{3}]".format(
            self.mode,
            self.kind,
            self.full_part_id,
            self.version
        )

class AutoCommitMessageBuilder:
    def build(self, event: SaveEvent, mode: Mode, version: str) -> CommitMessage:
        if not event.full_part_id:
            raise ValueError("'event.full_part_id' was never populated upstream.")
        if not event.editor_type:
            raise ValueError("'event.editor_type' was never populated upstream.")
        if not version:
            raise ValueError("'version' must not be empty.")

        kind = event.editor_type
        if kind not in ("Symbol", "Footprint"):
            raise ValueError("Unexpected 'editor_type' in 'SaveEvent: {!r}".format(kind))

        full_part_id = event.full_part_id

        return CommitMessage(mode = mode, kind = kind, full_part_id = full_part_id, version = version)
