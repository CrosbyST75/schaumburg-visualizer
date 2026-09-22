from dataclasses import dataclass
from typing import Any

Timestamp = int

@dataclass(frozen=True)
class RawEntry:
    source: str
    timestamp_ns: Timestamp
    fields: dict[str, Any]

@dataclass(frozen=True)
class Position:
    x : float
    y : float
    z : float
    timestamp_ns: Timestamp

@dataclass(frozen=True)
class Orientation:
    x : float
    y : float
    z : float
    w : float
    timestamp_ns: Timestamp
