from typing import Any
from dataclasses import dataclass

Timestamp = int

@dataclass(frozen=True)
class RawEntry:
    source:       str
    timestamp_ns: Timestamp
    fields:       dict[str, Any]
