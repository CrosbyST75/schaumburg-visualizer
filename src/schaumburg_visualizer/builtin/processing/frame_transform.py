from src.schaumburg_visualizer.core.registry import register_node
from typing import override
import numpy as np
from ...messages.spatial import Position, Orientation
from ...core import Node, Broker


@register_node("filter", "position_frame_transform")
class PositionFrameTransform(Node):
    """ With transform a position from one frame to another using a Tranformation matrix.
    """

    def __init__(self, entity_path : str, broker : Broker, cfg : dict):
        super().__init__(entity_path, broker)
        self.cfg = PositionFrameTransformConfig(cfg)
        self.pub = self.declare_publisher(f"{self.entity_path}")
        self.sub = self.declare_subscription(self.cfg.input_topic)

    @override
    def handle_message(self, message : Position):
        # Apply a matrix transformation and then publish
        pos_vec = message.to_homogenous_vector()
        frame_change_vec = self.cfg.transformation_matrix @ pos_vec
        
        self.pub.publish(
                Position(
                    frame_change_vec[0], 
                    frame_change_vec[1], 
                    frame_change_vec[2], 
                    message.timestamp_ns)
                )

@register_node("filter", "orientation_frame_transform")
class OrientationFrameTransform(Node):
    def __init__(self, entity_path : str, broker : Broker, cfg : dict):
        super().__init__(entity_path, broker)
        self.cfg = OrientationFrameTransformConfig(cfg)

        self.pub = self.declare_publisher(f"{self.entity_path}")
        self.sub = self.declare_subscription(f"{self.cfg.input_topic}")

    @override
    def handle_message(self, message : Orientation):
        rot_array  = message.to_rotation_matrix()
        new_rotation = self.cfg.rotation_matrix @ rot_array
        self.pub.publish(Orientation.from_rotation_matrix(new_rotation, message.timestamp_ns))

        

class PositionFrameTransformConfig:
    def __init__(self, cfg : dict):
        self.input_topic = cfg["input_topic"]
        self.transformation_matrix = np.array(cfg["transformation_matrix"], dtype=float)

class OrientationFrameTransformConfig:
    def __init__(self, cfg : dict):
        self.input_topic = cfg["input_topic"]
        self.rotation_matrix = np.array(cfg["rotation_matrix"], dtype=float)
