from typing import override
import numpy as np
from ...messages.spatial import Position, Orientation
from ...core import Node, Broker

class PositionFrameTransform(Node):
    """ With transform a position from one frame to another using a Tranformation matrix.
    """

    def __init__(self, entity_path : str, broker : Broker, transformation_matrix : np.ndarray):
        super().__init__(entity_path, broker)
        self.transform = transformation_matrix
        self.pub = self.declare_publisher(f"{self.entity_path}")

    @override
    def handle_message(self, message : Position):
        # Apply a matrix transformation and then publish
        pos_vec = message.to_homogenous_vector()
        frame_change_vec = self.transform @ pos_vec
        
        self.pub.publish(
                Position(
                    frame_change_vec[0], 
                    frame_change_vec[1], 
                    frame_change_vec[2], 
                    message.timestamp_ns)
                )

class OrientationFrameTransform(Node):
    def __init__(self, entity_path : str, broker : Broker, rotation_matrix : np.ndarray):
        super().__init__(entity_path, broker)
        self.rotation = rotation_matrix
        self.pub = self.declare_publisher(f"{self.entity_path}")

    @override
    def handle_message(self, message : Orientation):

        rot_array  = message.to_rotation_matrix()

        new_rotation = self.rotation @ rot_array

        self.pub.publish(Orientation.from_rotation_matrix(new_rotation, message.timestamp_ns))

        
