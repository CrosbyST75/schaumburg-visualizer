from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from .node import Node
    from .broker import Broker


class Publisher:
    """ Represents a publishing edge from node to a topic.

    A publisher holds information about its owner and the topic it is pushing data to.
    It is also responsible for the act of publishing data with the `publish()` func.
    """
    def __init__(self, broker : Broker, topic : str, owner : Node):
        self.broker = broker
        self.topic = topic
        self.owner = owner
        broker._register_pub(self)

    def publish(self, message : Any):
        self.broker.publish(self.topic, message)

    def unpublish(self):
        self.broker._remove_pub(self)

