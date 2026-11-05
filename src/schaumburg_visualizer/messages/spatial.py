from dataclasses import dataclass

import numpy as np
from scipy.spatial.transform import Rotation as Rot

from .raw import Timestamp


@dataclass(frozen=True)
class Position:
    x: float
    y: float
    z: float
    timestamp_ns: Timestamp

    # Should probably make this a protocol
    def to_homogenous_vector(self) -> np.ndarray:
        return np.array([self.x, self.y, self.z, 1.0])

    def serialize(self) -> dict[str, float]:
        return {"x": self.x, "y": self.y, "z": self.z}

    def get_time_ns(self) -> int:
        return self.timestamp_ns


@dataclass(frozen=True)
class Orientation:
    x: float
    y: float
    z: float
    w: float
    timestamp_ns: Timestamp

    def to_rotation_matrix(self) -> np.ndarray:
        return Rot.from_quat([self.x, self.y, self.z, self.w]).as_matrix()

    def as_quat(self) -> np.ndarray:
        return np.array([self.x, self.y, self.z, self.w])

    @classmethod
    def from_rotation_matrix(
        cls, R: np.ndarray, timestamp_ns: Timestamp
    ) -> "Orientation":
        x, y, z, w = Rot.from_matrix(R).as_quat()
        return cls(x=x, y=y, z=z, w=w, timestamp_ns=timestamp_ns)

    def serialize(self) -> dict[str, float]:
        return {"x": self.x, "y": self.y, "z": self.z, "w": self.w}

    def get_time_ns(self) -> int:
        return self.timestamp_ns

@dataclass(frozen=True)
class Point:
    data: float
    data_name: str
    timestamp_ns: Timestamp

    def serialize(self) -> dict[str, float]:
        return {self.data_name: self.data}

    def get_time_ns(self) -> int:
        return self.timestamp_ns
