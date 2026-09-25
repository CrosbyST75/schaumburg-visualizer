from typing import override

from ...messages.spatial import Position
from ...messages.raw import RawEntry
from ...core import Node, Broker

class PositionLoader(Node):
    def __init__(self, entity_path : str, broker : Broker, format : list[str]):
        super().__init__(entity_path, broker)
        self.format = format
        self.pub = self.declare_publisher(f"{self.entity_path}")

    @override
    def handle_message(self, message : RawEntry) -> None:
        x, y, z = (float(message.fields[k]) for k in self.format)
        self.pub.publish(Position(x, y, z, message.timestamp_ns))

