from loaders.domain_objects import SynchronizedData
from typing import Protocol

import rerun as rr
import numpy as np

class View(Protocol):
    def update(self, data: SynchronizedData):...


class TimeSeries:
    def __init__(self, entity_path: str):
        self.entity_path : str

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
