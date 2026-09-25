from typing import override, TYPE_CHECKING
from ...messages.spatial import Orientation
from ...messages.raw import RawEntry
from ...core import Node

if TYPE_CHECKING:
    from ...core import Broker

class OrientationLoader(Node):
    def __init__(self, topic_name : str, broker : Broker, format):
        super().__init__(topic_name, broker)
        self.format = format
        self.pub = self.declare_publisher(f"{self.entity_path}")

    @override
    def handle_message(self, message : RawEntry):
        x, y, z, w = (float(message.fields[k]) for k in self.format)
        self.pub.publish(Orientation(x, y, z, w, message.timestamp_ns))
