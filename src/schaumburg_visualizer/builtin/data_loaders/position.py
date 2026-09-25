from src.schaumburg_visualizer.core.registry import register_node
from typing import override

from ...messages.spatial import Position
from ...messages.raw import RawEntry
from ...core import Node, Broker

class PositionConfig:
    def __init__(self, cfg : dict):
        self.input_topic = cfg["input_topic"]
        self.format = cfg["format"]

        if len(self.format) != 3:
            raise ValueError(f"ERROR: Config file tried to configure position with {self.format}, which is a mismatch in size.")

@register_node("loader", "position")
class PositionLoader(Node):
    def __init__(self, entity_path : str, broker : Broker, cfg : dict):
        super().__init__(entity_path, broker)
        self.cfg = PositionConfig(cfg)

        self.pub = self.declare_publisher(f"{self.entity_path}")
        self.sub = self.declare_subscription(self.cfg.input_topic)

    @override
    def handle_message(self, message : RawEntry) -> None:
        x, y, z = (float(message.fields[k]) for k in self.cfg.format)
        self.pub.publish(Position(x, y, z, message.timestamp_ns))

