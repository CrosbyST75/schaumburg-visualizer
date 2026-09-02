from typing import Protocol
import rerun as rr
import numpy as np
from .domain_objects import SynchronizedData

class View(Protocol):
    def update(self, data : SynchronizedData):...


class SeriesView:
    def __init__(self, root):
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


class GeomView:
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
