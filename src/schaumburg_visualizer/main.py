import asyncio
from loaders.timestamp import NanosecondParser
from pathlib import Path
from .core.broker import Broker
from .builtin.sources.csv_source import CSVDataSource
from .builtin.data_loaders.orientation import OrientationLoader

if __name__ == "__main__":
    broker = Broker()
    path = Path("./data/OrinSync_Take 2026-08-05 03.34.38 PM.csv")
    csv = CSVDataSource("/optitrack_csv/raw_entry", broker, path, ["point_a_windows_time_ns"], NanosecondParser())

    ori = OrientationLoader("/optitrack/orientation", broker, ["rot_x", "rot_y", "rot_z", "rot_w"])

    
    asyncio.run(csv.start())
