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


# Flag to point at another config
if __name__ == "__main__":
    rr.init("demo", spawn=True)
    rr.log("/", rr.ViewCoordinates.RIGHT_HAND_Z_UP, static=True)
    build_graph(Path("./config.yaml"))

