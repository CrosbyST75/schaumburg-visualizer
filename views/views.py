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

    def update(self, data: SynchronizedData):
        # TODO make a rerun logging singleton
        rr.set_time(
                "sync_time",
                timestamp=np.datetime64(data.timestamp_ns, "ns"),
                )

        for stream, value in data.values.items():
            path = f"{self.entity_path}/{stream.replace('.', '/')}"
            if hasattr(value, "serialize"):
                for field_name, component in value.serialize().items():
                    rr.log(f"{path}/{field_name}", rr.Scalars(component))

@visual("3DView", {"position": Position, "orientation": Orientation})
class SpatialView:
    def __init__(self, entity_path, bindings: dict[str, str], config):
        self.entity_path = entity_path
        self.config = config
        self.bindings = bindings  

    def update(self, data: SynchronizedData):
        pos = data.values[self.bindings["position"]]
        orient = data.values[self.bindings["orientation"]]
        rr.log(self.entity_path, rr.Transform3D(
            translation=[pos.x, pos.y, pos.z], 
            rotation=rr.Quaternion(xyzw=[orient.x,orient.y, orient.z, orient.w])
        ))
