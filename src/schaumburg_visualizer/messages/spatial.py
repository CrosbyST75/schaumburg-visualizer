from dataclasses import dataclass
from .raw import Timestamp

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
