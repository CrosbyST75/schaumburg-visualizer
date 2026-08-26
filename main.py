# Read csv line
# Load timestamp
# Load grouped data

from datasource import CSVDataSource
from loaders.timestamp import ISOTimeParser, TimeParser
from loaders.loaders import PositionLoader, OrientationLoader
import asyncio

posLoader = PositionLoader(
        stream_name="optitrack.position",
        format=["pos_x", "pos_y", "pos_z"],
        )

orientationLoader = OrientationLoader(
        stream_name="optitrack.orientation",
        format=["rot_x", "rot_y", "rot_z", "rot_w"],
        )

async def main():
    parse = ISOTimeParser()

    optitrack = CSVDataSource(
        "optitrack",
        "./data/OrinSync_Take 2026-08-05 03.34.38 PM.csv",
        ["point_a_windows_time_iso"],
        time_parser=parse,
    )

    count = 0

    async for entry in optitrack.entries():
        print(f"source:    {entry.source}")
        print(f"timestamp: {entry.timestamp}")
        print(f"fields:    {entry.fields}")
        pos_point = posLoader.load(entry)
        orien_point = orientationLoader.load(entry)

        print("====")
        print(pos_point)
        print(orien_point)
        print("---")

        count += 1
        if count >= 5:
            break


if __name__ == "__main__":
    asyncio.run(main())
