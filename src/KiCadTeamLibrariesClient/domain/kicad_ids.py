from __future__ import annotations

from dataclasses import dataclass

@dataclass(frozen=True)
class KiCadLibAndPartId:
    library: str
    part: str

    @property
    def string(self) -> str:
        return "{0}:{1}".format(self.library, self.part)
    
    @classmethod
    def from_string(cls, text: str) -> KiCadLibAndPartId:
        data = text.strip()
        if not data:
            raise ValueError("KiCad library and part string must not be empty.")
        tokens = data.split(":", 1)
        if len(tokens) != 2:
            raise ValueError(
                "Invalid KiCad library-part ID: {!r}"
                " One, and only one, colon must be in the part ID, E.G., 'Library:Part'.".format(text)
            )
        library = tokens[0].strip()
        part = tokens[1].strip()
        if not library or not part:
            raise ValueError("A KiCad parts library, and name, must be non-empty.")
        return cls(library = library, part = part)
