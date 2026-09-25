from src.schaumburg_visualizer.messages.spatial import Position, Orientation
from typing import override
from src.schaumburg_visualizer.core import Broker, Node
import rerun as rr
import numpy as np

class Spatial_View(Node):
    def __init__(self, entity_path : str, broker : Broker, input_topic : str, cfg):
        super().__init__(entity_path, broker)
        self.declare_subscription(input_topic)

        rr.log(
                self.entity_path,
                rr.Boxes3D(half_sizes=[0.2, 0.2, 0.2],
                           colors=[255, 0, 0],
                           fill_mode=rr.components.FillMode.Solid),
                rr.TransformAxes3D(0.5),
                static=True
                )

    @override
    def handle_message(self, message):
        self.update_view(*message)

    def update_view(self, pos : Position, rot : Orientation):
        rr.set_time(
                "time",
                timestamp=np.datetime64(pos.timestamp_ns, "ns"),
                )
        rr.log(
                self.entity_path,
                rr.Transform3D(
                    translation=[pos.x, pos.y, pos.z],
                    rotation=rr.Quaternion(xyzw=[rot.x, rot.y, rot.z, rot.w])
                    )
                )


