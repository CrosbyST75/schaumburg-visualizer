# Read csv line
# Load timestamp
# Load grouped data

from pathlib import Path
from pipeline_builder import build_graph
from loaders.domain_objects import DataPoint, Orientation, SynchronizedData
from sync import Synchronizer
from sources.datasource import CSVDataSource
from loaders.timestamp import ISOTimeParser, TimeParser, SecondAndNanoParser, NanosecondParser
from loaders.loaders import PositionLoader, OrientationLoader
from views.views import TimeSeries, SpatialView
import asyncio
import rerun as rr
import numpy as np


class DiagnosticView:

    def __init__(self):
        self.frames = []

    def update(self, data: SynchronizedData):
        self.frames.append(data)

        print(
            f"\nReceived synchronized data "
            f"at {data.timestamp_ns} ns"
        )

        for stream, value in data.values.items():
            print(f"  {stream}: {value}")

REMAP_MATRIX = np.array([
    [0, 0, 1],   # world x <- sensor z
    [1, 0, 0],   # world y <- sensor x
    [0, 1, 0],   # world z <- sensor y
])


# views should take in a config (dict)
class Render_3D():
    def __init__(self, position_stream: str, orientation_stream: str, root: str = "robot/body"):

        self.position_stream = position_stream
        self.orientation_stream = orientation_stream
        self.root = root
        self.entity_path = f"{root}/box"
        rr.log(
                root,
                rr.Transform3D(
                    rotation=rr.RotationAxisAngle(axis=[1, 0, 0], degrees=90),
                ),
                static=True,
                )

        rr.log(
                self.entity_path,
                rr.Boxes3D(half_sizes=[0.2, 0.2, 0.2], colors=[255, 0, 0], fill_mode=rr.components.FillMode.Solid),
                # rr.Transform3D(
                #     rotation=rr.RotationAxisAngle(axis=[1, 0, 0], degrees=90),
                #     ),
                rr.TransformAxes3D(0.5),
                static=True
                )

    def update(self, data: SynchronizedData):
        position = data.values.get(self.position_stream)
        orientation = data.values.get(self.orientation_stream)
        if position is None or orientation is None:
            return

        rr.set_time("sync_time", timestamp=np.datetime64(data.timestamp_ns, "ns"))
        rr.log(
            self.entity_path,
            rr.Transform3D(
                translation=[position.x, position.y, position.z],
                rotation=rr.Quaternion(
                    xyzw=[orientation.x, orientation.y, orientation.z, orientation.w]
                ),
            ),
        )

class SeriesView:
    def __init__(self, root: str = "robot"):
        self.root = root

    def update(self, data: SynchronizedData):
        rr.set_time(
            "sync_time",
            timestamp=np.datetime64(data.timestamp_ns, "ns"),
        )
        for stream, value in data.values.items():
            entity_path = f"{self.root}/{stream.replace('.', '/')}"
            if hasattr(value, "serialize"):
                for field_name, component in value.serialize().items():
                    rr.log(f"{entity_path}/{field_name}", rr.Scalars(component))
            else:
                rr.log(entity_path, rr.Scalars(value))


posLoader = PositionLoader(
    stream_name="optitrack.position",
    format=["pos_x", "pos_y", "pos_z"],
)
orientationLoader = OrientationLoader(
    stream_name="optitrack.orientation",
    format=["rot_x", "rot_y", "rot_z", "rot_w"],
)
imu_orientation_loader = OrientationLoader(
    stream_name="imu.orientation",
    format=["quat_x", "quat_y", "quat_z", "quat_w"],
)

async def consume(source, sync, loaders, limit=None):
    count = 0
    async for entry in source.entries():
        for loader in loaders:
            point = loader.load(entry)
            if point is not None:
                sync.add(loader.stream_name, point)
        count += 1
        if limit is not None and count >= limit:
            break

async def main(sync):
    parse = NanosecondParser()
    second_nano = SecondAndNanoParser()

    optitrack = CSVDataSource(
        "optitrack",
        "./data/OrinSync_Take 2026-08-05 03.34.38 PM.csv",
        ["point_a_windows_time_ns"],
        time_parser=parse,
    )

    imu = CSVDataSource(
        "imu",
        "./data/ism6hg256x_2026-08-05_15-34-38.csv",
        ["timestamp_s", "timestamp_ns"],
        time_parser=second_nano,
    )

    await asyncio.gather(
        consume(optitrack, sync, [posLoader, orientationLoader]),
        consume(imu, sync, [imu_orientation_loader]),
    )

if __name__ == "__main__":
    rr.init("demo", spawn=True)
    rr.log("/", rr.ViewCoordinates.RIGHT_HAND_Z_UP, static=True)
    build_graph(Path("./config.yaml"))

    # rr.init("demo", spawn=True)
    # rr.log("/", rr.ViewCoordinates.RIGHT_HAND_Z_UP, static=True)
    # sync = Synchronizer()
    # robot = Render_3D(position_stream="optitrack.position", orientation_stream="optitrack.orientation")
    # sync.subscribe(
    #     streams=["optitrack.position", "optitrack.orientation"],
    #     callback=robot.update,
    # )
    # series_view = SeriesView(root="robot")
    # sync.subscribe(streams=["optitrack.orientation"], callback=series_view.update)
    # sync.subscribe(streams=["imu.orientation"], callback=series_view.update)
    # sync.subscribe(streams=["optitrack.position"], callback=series_view.update)
    # asyncio.run(main(sync))
