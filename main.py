# Read csv line
# Load timestamp
# Load grouped data

from loaders.domain_objects import DataPoint, Orientation, SynchronizedData
from sync import Synchronizer
from datasource import CSVDataSource
from loaders.timestamp import ISOTimeParser, TimeParser, SecondAndNanoParser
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
async def consume(source, limit=5):
    count = 0
    async for entry in source.entries():
        print(f"source:    {entry.source}")
        print(f"timestamp: {entry.timestamp_ns}")
        print(f"fields:    {entry.fields}")
        print("====")
        count += 1
        if count >= limit:
            break

async def main():
    parse = ISOTimeParser()
    second_nano = SecondAndNanoParser()

    optitrack = CSVDataSource(
        "optitrack",
        "./data/OrinSync_Take 2026-08-05 03.34.38 PM.csv",
        ["point_a_windows_time_iso"],
        time_parser=parse,
    )

    imu = CSVDataSource(
        "imu",
        "./data/ism6hg256x_2026-08-05_15-34-38.csv",
        ["timestamp_s", "timestamp_ns"],
        time_parser=second_nano,
    )

    await asyncio.gather(
        consume(optitrack),
        consume(imu),
    )



if __name__ == "__main__":
    sync = Synchronizer()
    diagnostic_view = DiagnosticView()

    sync.subscribe(
        streams=[
            "imu.orientation",
            "optitrack.orientation",
        ],
        callback=diagnostic_view.update,
    )
    sync.add(
        "imu.orientation",
        DataPoint(
            stream="orientation",
            timestamp_ns=0,
            value=Orientation(
                0.0, 0.0, 0.0, 1.0
            ),
        ),
    )

    sync.add(
        "imu.orientation",
        DataPoint(
            stream="orientation",
            timestamp_ns=1_000_000_000,
            value=Orientation(
                0.0,
                0.0,
                0.70710678,
                0.70710678,
            ),
        ),
    )

    # OptiTrack
    sync.add(
        "optitrack.orientation",
        DataPoint(
            stream="orientation",
            timestamp_ns=500_000_000,
            value=Orientation(
                0.0,
                0.0,
                0.38268343,
                0.92387953,
            ),
        ),
    )
    asyncio.run(main())
