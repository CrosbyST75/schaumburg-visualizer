from typing import Generic, TypeVar, Optional
from abc import ABC, abstractmethod
from .domain_objects import RawEntry, DataPoint, Orientation, Position

T = TypeVar("T")

class Loader(ABC, Generic[T]):
    """
    Converts RawEntry -> DataPoint[T]
    """

    def __init__(self, stream_name : str, format: list[str]):
        self.stream_name = stream_name
        self.format = format

    @abstractmethod
    def load(self, entry : RawEntry) -> DataPoint[T]:...


class OrientationLoader(Loader[Orientation]):
    def load(self, entry: RawEntry) -> DataPoint[Orientation]:
        x, y, z, w = (float(entry.fields[k]) for k in self.format)

        return DataPoint(
                stream=self.stream_name,
                timestamp_ns=entry.timestamp_ns,
                value=Orientation(x, y, z, w)
                )

class PositionLoader(Loader[Position]):
    def load(self, entry: RawEntry) -> DataPoint[Position]:
        x, y, z = (float(entry.fields[k]) for k in self.format)

        return DataPoint(
                stream=self.stream_name,
                timestamp_ns=entry.timestamp_ns,
                value=Position(x, y, z)
                )
