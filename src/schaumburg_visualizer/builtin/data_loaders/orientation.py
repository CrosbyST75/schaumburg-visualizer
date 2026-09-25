from src.schaumburg_visualizer.core.registry import register_node
from typing import override, TYPE_CHECKING
from ...messages.spatial import Orientation
from ...messages.raw import RawEntry
from ...core import Node

if TYPE_CHECKING:
    from ...core import Broker

class OrientationConfig:
    def __init__(self, cfg : dict):
        self.input_topic = cfg["input_topic"]
        self.format = cfg["format"]

        if len(self.format) != 4:
            raise ValueError(f"ERROR: Config file tried to configure quaternion rotation with {self.format}, which is a mismatch in size.")

@register_node("loader", "orientation")
class OrientationLoader(Node):
    def __init__(self, entity_path : str, broker : Broker, cfg : dict):
        super().__init__(entity_path, broker)
        self.cfg = OrientationConfig(cfg)

        self.pub = self.declare_publisher(f"{self.entity_path}")
        self.sub = self.declare_subscription(self.cfg.input_topic)

    @override
    def handle_message(self, message : RawEntry):
        x, y, z, w = (float(message.fields[k]) for k in self.cfg.format)
        self.pub.publish(Orientation(x, y, z, w, message.timestamp_ns))
