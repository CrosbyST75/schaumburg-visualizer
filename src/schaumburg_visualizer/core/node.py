from abc import ABC, abstractmethod
from typing import Callable, Any
from .subscriber import Subscription
from .publisher import Publisher
from .broker import Broker

class Node(ABC):
    """Base class structure for the objects that pass messages around to one another.

    A single node is an object that can publish and subscriber to other nodes through a Broker.
    """
    def __init__(self, entity_path : str, broker : Broker):
        """Creates a node class.

        Args:
            name : The name of the node, useful for logs and debugging (Not part of the topics).
            broker : A global dependency injection that manages the routing of different Nodes.
        """
        self.broker = broker
        self.entity_path = entity_path

        self.subscriptions : list[Subscription] = []
        self.publications : dict[str, Publisher] = {}

    def declare_publisher(self, topic : str) -> Publisher:
        """Defines where this node will send a packet of data to.

        This method is meant to be used as forward declaration, meaning
        that you should declare the publisher way before you start publishing data,
        so the broker can verify connections.

        Args:
            topic : The string location to publish data to (NOTE: Many nodes can publish to the same topic)

        Returns:
            A Publisher object who's calls .publish() will move data to the topic described above.
        """
        if topic in self.publications:
            # Maybe we should fail loudly here, if a user is trying to make a new publisher in that node
            # technically we hide the fact that it already existed, which a user may want to know.
            return self.publications[topic]
        pub = Publisher(self.broker, topic, self)
        self.publications[topic] = pub

        return pub

    def declare_subscription(self, topic : str, callback : Callable[[Any], None] | None =None ) -> Subscription:
        """Forward defines what topic this node will listen to the callback function that should
        trigger on sample.

        Args:
            topic : The string location of publishing data.
            callback : A function defined as callback(message : Any) -> None:. If none is provided the Node
            will try to use its internal handle_message() func if it is defined.
        Returns:
            A subscription object, which holds information about the connection and its callbacks.
        """
        sub = Subscription(self.broker, topic, self)
        sub.add_callback(callback or self.handle_message)
        self.subscriptions.append(sub)
        return sub

    # ToDo: Might have to edit this in the future, since it technically keeps the type object scope at Any
    # Which could cause problems for the children that are narrowing the scope
    @abstractmethod
    def handle_message(self, message: Any) -> None:...
