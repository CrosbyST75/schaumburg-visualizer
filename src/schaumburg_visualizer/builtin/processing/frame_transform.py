from typing import override

import numpy as np

from src.schaumburg_visualizer.core.registry import register_node

from ...core import Broker, Node
from ...messages.spatial import Orientation, Position


@register_node("filter", "position_frame_transform")
class PositionFrameTransform(Node):
    """With transform a position from one frame to another using a Tranformation matrix."""

    def __init__(self, entity_path: str, broker: Broker, cfg: dict):
        super().__init__(entity_path, broker)
        self.cfg = PositionFrameTransformConfig(cfg)
        self.pub = self.declare_publisher(f"{self.entity_path}")
        self.sub = self.declare_subscription(self.cfg.input_topic)

    @override
    def handle_message(self, message: Position):
        # Apply a matrix transformation and then publish
        pos_vec = message.to_homogenous_vector()
        if self.cfg.side == "left":
            frame_change_vec = self.cfg.transformation_matrix @ pos_vec

        self.pub.publish(
            Position(
                frame_change_vec[0],
                frame_change_vec[1],
                frame_change_vec[2],
                message.timestamp_ns,
            )
        )


def quat_mul(a, b):
    """Hamilton product, quaternions in (x, y, z, w) order."""
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return np.array(
        [
            aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz,
        ]
    )


@register_node("filter", "orientation_frame_transform")
class OrientationFrameTransform(Node):
    def __init__(self, entity_path: str, broker: Broker, cfg: dict):
        super().__init__(entity_path, broker)
        self.cfg = OrientationFrameTransformConfig(cfg)
        self.pub = self.declare_publisher(f"{self.entity_path}")
        self.sub = self.declare_subscription(f"{self.cfg.input_topic}")

        # Convert the fixed rotation once; pick w >= 0 so identity -> (0,0,0,1)
        q = Orientation.from_rotation_matrix(self.cfg.rotation_matrix, 0)
        self.q_cfg = np.array([q.x, q.y, q.z, q.w])
        if self.q_cfg[3] < 0:
            self.q_cfg = -self.q_cfg

    @override
    def handle_message(self, message: Orientation):
        q_in = np.array([message.x, message.y, message.z, message.w])
        if self.cfg.side == "left":
            x, y, z, w = quat_mul(self.q_cfg, q_in)
        else:
            x, y, z, w = quat_mul(q_in, self.q_cfg)

        self.pub.publish(Orientation(x, y, z, w, message.timestamp_ns))


class PositionFrameTransformConfig:
    def __init__(self, cfg: dict):
        self.input_topic = cfg["input_topic"]
        self.transformation_matrix = np.array(cfg["transformation_matrix"], dtype=float)
        self.side = cfg.get("side", "left")


class OrientationFrameTransformConfig:
    def __init__(self, cfg: dict):
        self.input_topic = cfg["input_topic"]
        if "rotation_matrix" in cfg:
            self.rotation_matrix = np.array(cfg["rotation_matrix"], dtype=float)
        else:
            self.rotation_matrix = np.identity(3, dtype=float)
        self.side = cfg.get("side", "left")
