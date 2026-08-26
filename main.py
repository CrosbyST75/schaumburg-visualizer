# Read csv line
# Load timestamp
# Load grouped data

from loaders.domain_objects import DataPoint, Orientation, SynchronizedData
from sync import Synchronizer
from datasource import CSVDataSource
from loaders.timestamp import ISOTimeParser, TimeParser, SecondAndNanoParser, NanosecondParser
from loaders.loaders import PositionLoader, OrientationLoader
import asyncio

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
    sync = Synchronizer()
    diagnostic_view = DiagnosticView()
    sync.subscribe(
        streams=["imu.orientation", "optitrack.orientation"],
        callback=diagnostic_view.update,
    )
    asyncio.run(main(sync))
