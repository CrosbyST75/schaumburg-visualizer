from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from .subscriber import Subscription
    from .publisher import Publisher

class Broker:
    """A manager/router of different subscribers and publishers.

    A broker is a singleton object, that manages the routing of a visualizer DAG.
    Whenever an object wants to subscribe to data from another object the broker manages that connection.
    The broker does not know or care about the data being passed around, it is only concerned about managing
    the connections.
    """

    def __init__(self):
        self.subscribers : dict[str, list[Subscription]]= {}
        self.publishers : dict[str, list[Publisher]]= {}

    def publish(self, topic : str, message : Any):
        for sub in self.subscribers.get(topic, []):
            sub._receive(message)

    def _register_sub(self, sub : Subscription):
        self.subscribers.setdefault(
                sub.topic,
                []
                ).append(sub)
        # Log

    def _remove_sub(self, sub : Subscription):
        subscriptions = self.subscribers.get(sub.topic, [])

        if sub in subscriptions:
            subscriptions.remove(sub)

        if not subscriptions:
            self.subscribers.pop(sub.topic, None)

    def _register_pub(self, pub : Publisher):
        self.publishers.setdefault(
                pub.topic,
                []
                ).append(pub)
        # Log

    def _remove_pub(self, pub : Publisher):
        pubs = self.publishers.get(pub.topic, [])

        if pub in pubs:
            pubs.remove(pub)

        if not pubs:
            self.publishers.pop(pub.topic, None)

    # Debug and validation functions
    def build_dependancy_graph(self) -> dict[str, set[str]]:
        """Constructs a graph of all the nodes registered to the broker, where a directed edge
        represents publishing data to a subscriber

        NOTE: Does not validate the produced graph, a proper pipeline should be Acyclic.

        Returns:
            A graph, useful for visualizng the connections
        """

        graph: dict[str, set[str]] = {}
        
        # A topic can have multiple publishers so we need to extract the full set
        for topic, pubs in self.publishers.items():
            # List comprehension, retrieveing all the subscribers names from the topic set
            subscriber_names = {
                    sub.owner.entity_path for sub in self.subscribers.get(topic, [])
                    }
            for pub in pubs:
                graph.setdefault(pub.owner.entity_path, set()).update(subscriber_names)

        return graph

    def validate(self) -> list[str]:
        """Creates a list of warnings about orphaned topics for both subscribers and publishers.

        Intended to be run after all the nodes are constructed and wired, but before the sources start
        producing data.

        TODO: Look into the feasability of this method also validating i/o between nodes.

        Returns:
            List of warning strings
        """

        warnings : list[str] = []

        # Makes a set all the combined topics with no duplicates
        all_topics = set(self.publishers) | set(self.subscribers)

        for topic in sorted(all_topics):
            has_pub = topic in self.publishers and len(self.publishers[topic]) > 0
            has_sub = topic in self.subscribers and len(self.subscribers[topic]) > 0

            if not has_pub and has_sub:
                subs = [s.owner.entity_path for s in self.subscribers[topic]]
                warnings.append(
                    f"Topic '{topic}' has subscriber(s) {subs} but no publisher"
                )
            if has_pub and not has_sub:
                pubs = [p.owner.entity_path for p in self.publishers[topic]]
                warnings.append(
                    f"Topic '{topic}' has publisher(s) {pubs} but no subscriber"
                )

        return warnings

