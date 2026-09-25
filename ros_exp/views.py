from ros_exp.messages import Position, Orientation
from ros_exp.node import Node
import rerun as rr
import numpy as np

class Spatial_View(Node):
    def __init__(self, name, broker, input_topic, cfg):
        super().__init__(name, broker)
        self.declare_subscription(input_topic, self.callback)
        
        rr.log(
                self.entity_path,
                rr.Boxes3D(half_sizes=[0.2, 0.2, 0.2],
                           colors=[255, 0, 0],
                           fill_mode=rr.components.FillMode.Solid),
                rr.TransformAxes3D(0.5),
                static=True
                )


        
    def callback(self, message):
        self.update_view(*message)


    def update_view(self, pos : Position, rot : Orientation):
        # Something to do with rerun to update position

        rr.set_time(
                "time",
                timestamp=np.datetime64(pos.timestamp_ns, "ns"),
                )
        rr.log(
                self.name,
                rr.Transform3D(
                    translation=[pos.x, pos.y, pos.z],
                    rotation=rr.Quaternion(xyzw=[rot.x, rot.y, rot.z, rot.w])
                    )
                )
            
