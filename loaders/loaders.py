from registry import loader
from .base import Loader
from .domain_objects import RawEntry, DataPoint, Orientation, Position


@loader("orientation", Orientation)
class OrientationLoader(Loader[Orientation]):
    def load(self, entry: RawEntry) -> DataPoint[Orientation]:
        x, y, z, w = (float(entry.fields[k]) for k in self.format)

        return DataPoint(
                stream=self.stream_name,
                timestamp_ns=entry.timestamp_ns,
                value=Orientation(x, y, z, w)
                )

@loader("position", Position)
class PositionLoader(Loader[Position]):
    def load(self, entry: RawEntry) -> DataPoint[Position]:
        x, y, z = (float(entry.fields[k]) for k in self.format)

        return DataPoint(
                stream=self.stream_name,
                timestamp_ns=entry.timestamp_ns,
                value=Position(x, y, z)
                )
