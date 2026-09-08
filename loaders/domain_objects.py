from typing import Any, TypeVar, Generic, Protocol, Self, runtime_checkable
from dataclasses import dataclass
from scipy.spatial.transform import Rotation, Slerp

@runtime_checkable
class Interpolatable(Protocol):
    def interpolate(self, other: "Self", alpha : float) -> "Self":...
@runtime_checkable
class Serializable(Protocol):
    def serialize(self) -> dict[str, float]:...

Timestamp = int
T = TypeVar("T")

@dataclass(frozen=True)
class Position:
    """3D Position"""
    x : float
    y : float 
    z : float

    def serialize(self) -> dict[str, float]:
        return {"x" : self.x, "y" : self.y, "z" : self.z}

    def interpolate(
            self,
            other: "Position",
            alpha: float,
        ) -> "Position":
            return Position(
                x=self.x + (other.x - self.x) * alpha,
                y=self.y + (other.y - self.y) * alpha,
                z=self.z + (other.z - self.z) * alpha,
            )

@dataclass(frozen=True)
class Orientation:
    """Quaternion orientation"""
    x: float 
    y: float
    z: float
    w: float

    def serialize(self) -> dict[str, float]:
        return {"x" : self.x, "y" : self.y, "z" : self.z, "w" : self.w}

    def interpolate(
        self,
        other: "Orientation",
        alpha: float,
    ) -> "Orientation":
        """SLERP between this orientation and another."""

        rotations = Rotation.from_quat([
            [
                self.x,
                self.y,
                self.z,
                self.w,
            ],
            [
                other.x,
                other.y,
                other.z,
                other.w,
            ],
        ])

        slerp = Slerp([0.0, 1.0], rotations)

        result = slerp([alpha])[0]
        x, y, z, w = result.as_quat()

        return Orientation(x=x, y=y, z=z, w=w)

@dataclass(frozen=True)
class RawEntry:
    source: str
    timestamp_ns: Timestamp
    fields: dict[str, Any]

@dataclass(frozen=True)
class DataPoint():
    stream: str
    timestamp_ns: Timestamp
    value: Interpolatable

@dataclass(frozen=True)
class SynchronizedData:
    timestamp_ns: Timestamp
    values : dict[str, DataPoint[Any]]
