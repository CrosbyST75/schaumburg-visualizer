from typing import Any, TypeVar, Generic
from dataclasses import dataclass

Timestamp = int
T = TypeVar("T")

@dataclass(frozen=True)
class Position:
    """3D Position"""
    x : float
    y : float 
    z : float

@dataclass(frozen=True)
class Orientation:
    """Quaternion orientation"""
    x: float 
    y: float
    z: float
    w: float

@dataclass(frozen=True)
class RawEntry:
    source: str
    timestamp: Timestamp
    fields: dict[str, Any]

@dataclass(frozen=True)
class DataPoint(Generic[T]):
    stream: str
    timestamp: Timestamp
    value: T


