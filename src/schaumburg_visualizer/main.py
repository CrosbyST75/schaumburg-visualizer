from src.schaumburg_visualizer.builtin.sinks.spatial_view import Spatial_View
from src.schaumburg_visualizer.builtin.processing.await_sync import AproxTimeSync
from src.schaumburg_visualizer.builtin.processing.frame_transform import OrientationFrameTransform, PositionFrameTransform
import asyncio
from loaders.timestamp import NanosecondParser, SecondAndNanoParser
from pathlib import Path
from .core.broker import Broker
from .builtin.sources.csv_source import CSVDataSource
from .builtin.sources.base import DataSource

from .builtin.data_loaders.orientation import OrientationLoader
from src.schaumburg_visualizer.builtin.data_loaders.position import PositionLoader

import rerun as rr
import numpy as np

async def run_sources(sources : list[DataSource]):
    await asyncio.gather(*(source.start() for source in sources))

if __name__ == "__main__":

    rr.init("demo", spawn=True)
    rr.log("/", rr.ViewCoordinates.RIGHT_HAND_Z_UP, static=True)
    broker = Broker()
    path = Path("./data/OrinSync_Take 2026-08-05 03.34.38 PM.csv")
    csv = CSVDataSource("/optitrack_csv/raw_entry", broker, path, ["point_a_windows_time_ns"], NanosecondParser())

    imu_path = Path("./data/ism6hg256x_2026-08-05_15-34-38.csv")
    imu_csv = CSVDataSource("/imu_csv/raw_entry", broker, imu_path,["timestamp_s", "timestamp_ns"], SecondAndNanoParser())

    pos = PositionLoader("/optitrack/position", broker, ["pos_x", "pos_y", "pos_z"])
    pos.declare_subscription("/optitrack_csv/raw_entry")
    ori = OrientationLoader("/optitrack/orientation", broker, ["rot_x", "rot_y", "rot_z", "rot_w"])
    ori.declare_subscription("/optitrack_csv/raw_entry")


    ori = OrientationLoader("/imu/orientation", broker, ["quat_x", "quat_y", "quat_z", "quat_w"])
    ori.declare_subscription("/imu_csv/raw_entry")
    # Rotation vector
    R = np.array([
        [1, 0, 0],
        [0, 0, -1],
        [0, 1, 0]])
    RT = np.array([
        [1, 0, 0, 0],
        [0, 0, -1, 0],
        [0, 1, 0, 0],
        [0, 0, 0, 1]])
    oFrame = OrientationFrameTransform("/optitrack/world/orientation", broker, R)
    sensor_to_robot_ori_sub = oFrame.declare_subscription("/optitrack/orientation")

    
    pFrame = PositionFrameTransform("/optitrack/world/position", broker, RT)
    sensor_to_robot_pos_sub = pFrame.declare_subscription("/optitrack/position")

    sync_node = AproxTimeSync(
            "sync",
            broker,
            topics=["/optitrack/world/position", "/optitrack/world/orientation"],
            output_topic="/sync/pose"
            )

    sync_node2 = AproxTimeSync(
            "sync2",
            broker,
            topics=["/optitrack/world/position", "/imu/orientation"],
            output_topic="/sync/pose2"
            )

    view = Spatial_View("/robot/pose", broker, "/sync/pose", None)
    view2 = Spatial_View("/robot/pose2", broker, "/sync/pose2", None)
    
    warnings = broker.validate()
    for w in warnings:
        print(f"WARNING: {w}")
    print("====")
    asyncio.run(run_sources([csv, imu_csv]))
    sync_node.close()
