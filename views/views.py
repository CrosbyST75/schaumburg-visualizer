from PIL.ImageColor import colormap
from views.registry import visual
from loaders.domain_objects import SynchronizedData, Serializable, Position, Orientation
from typing import Protocol

import rerun as rr
import numpy as np

@visual("TimeSeries", {"serial" : Serializable})
class TimeSeries:
    def __init__(self, entity_path, bindings: dict[str, str], config):

        self.entity_path : str = entity_path
        self.bindings = bindings
        self.config = config
        # parse coonfig

    def update(self, data: SynchronizedData):
        # TODO make a rerun logging singleton
        rr.set_time(
                "sync_time",
                timestamp=np.datetime64(data.timestamp_ns, "ns"),
                )
        serial = data.values[self.bindings["serial"]]
        for field_name, component in serial.serialize().items():
            rr.log(f"{self.entity_path}/{field_name}", rr.Scalars(component))
        # path = f"{self.entity_path}/{stream.replace('.', '/')}"

        # for stream, value in data.values.items():
        #     path = f"{self.entity_path}/{stream.replace('.', '/')}"
        #     if hasattr(value, "serialize"):
        #         for field_name, component in value.serialize().items():
        #             rr.log(f"{path}/{field_name}", rr.Scalars(component))

@visual("3DView", {"position": Position, "orientation": Orientation})
class SpatialView:
    def __init__(self, entity_path, bindings: dict[str, str], config):
        self.entity_path = f"{entity_path}/box"
        self.config = config
        self.bindings = bindings
        # Parse config
        # Configs with defaults
        color = self.config["color"]
        size = self.config["size"]
        fill_mode = self.config["fill_mode"]
        rr.log(
                entity_path,
                rr.Transform3D(
                    rotation=rr.RotationAxisAngle(axis=[1, 0, 0], degrees=90),
                ),
                static=True,
                )

        rr.log(
                self.entity_path,
                rr.Boxes3D(half_sizes=size,
                           colors=color,
                           fill_mode=rr.components.FillMode.Solid
                           ),
                rr.TransformAxes3D(0.5),
                static=True
                )

    def update(self, data: SynchronizedData):
        pos = data.values[self.bindings["position"]]
        orient = data.values[self.bindings["orientation"]]
        rr.log(self.entity_path, rr.Transform3D(
            translation=[pos.x, pos.y, pos.z], 
            rotation=rr.Quaternion(xyzw=[orient.x,orient.y, orient.z, orient.w])
        ))
