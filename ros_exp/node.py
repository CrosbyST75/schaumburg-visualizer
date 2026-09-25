from typing import Callable, Any
class Broker:
    """
    Routes messages from publishers to subscriptions.

    The broker doesn't know anything about message types.
    """
    def __init__(self):
        self.subscribers : dict[str, list[Subscription]] = {}
        self.publishers : dict[str, list[Publisher]] = {}
    def _register_sub(self, sub : Subscription):
        self.subscribers.setdefault(
                sub.topic,
                []
                ).append(sub)
        print(f"{sub.topic} has been subscribed to")

    def _remove_sub(self, sub : Subscription):
        subscriptions = self.subscribers.get(sub.topic, [])

        if sub in subscriptions:
            subscriptions.remove(sub)

        if not subscriptions:
            self.subscribers.pop(sub.topic, None)

    def _register_pub(self, pub : Publisher):
        self.publishers.setdefault(pub.topic, []).append(pub)
        print(f"{pub.topic} has a new publisher: {pub.owner.name}")

    def _remove_pub(self, pub : Publisher):
        pubs = self.publishers.get(pub.topic, [])

        if pub in pubs:
            pubs.remove(pub)

        if not pubs:
            self.publishers.pop(pub.topic, None)

    def publish(self, topic: str, message : Any):
        # print(f"Publishing to topic: {topic}")
        for sub in self.subscribers.get(topic, []):
            sub._receive(message)

    def build_dependency_graph(self) -> dict[str, set[str]]:
        """
        Returns node_name -> set of node_names that receive data from it,
        derived from shared topics between publishers and subscribers.
        """
        graph: dict[str, set[str]] = {}

        for topic, pubs in self.publishers.items():
            subscriber_names = {
                sub.owner.name for sub in self.subscribers.get(topic, [])
            }
            for pub in pubs:
                graph.setdefault(pub.owner.name, set()).update(subscriber_names)

        return graph

    def validate(self) -> list[str]:
        """
        Returns a list of warnings about orphaned topics:
        publishers with no subscribers, or subscribers with no publishers.
        Intended to be run after all nodes are constructed from YAML,
        before any datasource starts producing messages.
        """
        warnings = []
        all_topics = set(self.publishers) | set(self.subscribers)

        for topic in sorted(all_topics):
            has_pub = topic in self.publishers and len(self.publishers[topic]) > 0
            has_sub = topic in self.subscribers and len(self.subscribers[topic]) > 0

            if not has_pub and has_sub:
                subs = [s.owner.name for s in self.subscribers[topic]]
                warnings.append(
                    f"Topic '{topic}' has subscriber(s) {subs} but no publisher"
                )
            if has_pub and not has_sub:
                pubs = [p.owner.entity_path for p in self.publishers[topic]]
                warnings.append(
                    f"Topic '{topic}' has publisher(s) {pubs} but no subscriber"
                )

        return warnings

class Subscription:
    """
    Represents a subscription to a single topic.

    A subscription can have multiple callbacks attached to it.
    The broker only knows about the Subscription's internal receive method.
    """
    def __init__(self, broker : Broker, topic : str, owner : Node):
        self.broker = broker
        self.topic = topic
        self.owner = owner
        self.callbacks: list[Callable[[Any], None]] = []

        broker._register_sub(self)

    def add_callback(self, callback : Callable[[Any], None]):
        self.callbacks.append(callback)
        print(f"{self.topic} has a new callback added: {self.owner}")

    def remove_callback(self, callback : Callable[[Any], None]):
        self.callbacks.remove(callback)

    def _receive(self, message : Any):
        """Called via the broker"""
        for callback in self.callbacks:
            callback(message)

    def unsubscribe(self):
        self.broker._remove_sub(self)

class Publisher:
    def __init__(self, broker : Broker, topic : str, owner : "Node"):
        self.broker = broker
        self.topic = topic
        self.owner = owner
        broker._register_pub(self)

    def publish(self, message: Any):
        self.broker.publish(self.topic, message)

    def unpublish(self):
        self.broker._remove_pub(self)

class Node:
    """
    Base class for things that publish and sub to topics
    """

    def __init__(self, name : str, broker : Broker):
        self.name = name 
        self.broker = broker
        self.subscriptions : list[Subscription] = []
        self.publications : dict[str, Publisher] = {}

    def declare_publisher(self, topic: str) -> Publisher:
        if topic in self.publications:
            return self.publications[topic]
        pub = Publisher(self.broker, topic, self)
        self.publications[topic] = pub
        return pub


    def declare_subscription(self, topic : str, callback : Callable[[Any], None] | None=None) -> Subscription:
        sub = Subscription(self.broker, topic, self)
        if callback is None:
            sub.add_callback(self.callback)
        else:
            sub.add_callback(callback)
        self.subscriptions.append(sub)
        return sub

    def callback(self, message) -> None:...

    def publish(self, topic: str, message: Any):
        self.declare_publisher(topic).publish(message)

    def subscribe(self, topic: str, callback: Callable[[Any], None]) -> Subscription:
        return self.declare_subscription(topic, callback)
