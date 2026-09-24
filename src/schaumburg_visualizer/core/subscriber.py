from typing import Any, Callable, TYPE_CHECKING

if TYPE_CHECKING:
    from .node import Node
    from .broker import Broker

class Subscription:
    """Represents an edge where topic data flows to it.

    A Subscription keeps track the functions it has to call on a sample event and the topic it listens to.
    """

    def __init__(self, broker : Broker, topic : str, owner : Node):
        self.broker = broker
        self.topic = topic
        self.owner = owner
        self.callbacks: list[Callable[[Any], None]] = []

        broker._register_sub(self)

    def add_callback(self, callback : Callable[[Any], None]):
        self.callbacks.append(callback)
        # Log statement here

    def remove_callback(self, callback : Callable[[Any], None]):
        self.callbacks.remove(callback)

    def _receive(self, message : Any):
        for callback in self.callbacks:
            callback(message)

    def unsubscribe(self):
        self.broker._remove_sub(self)
