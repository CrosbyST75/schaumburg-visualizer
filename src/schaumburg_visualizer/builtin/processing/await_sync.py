from src.schaumburg_visualizer.core.registry import register_node
from typing import override
from collections import deque
from ...core import Node, Broker, Subscription


@register_node("filter", "approx_time_sync")
class AproxTimeSync(Node):
    """
    Approximately time-synchronizes messages across multiple topics.
 
    Emits a tuple of messages -- one per subscribed topic -- whose
    timestamps all fall within `slop_ns` of each other. Each message is
    used in at most one output set, and the set chosen for a given
    message is the nearest-neighbour one, not merely the first that
    happens to fit.
 
    The matching decision is made on queue *heads* only, and is deferred
    until enough data has arrived to prove the choice is locally optimal.
    That makes the result independent of the order in which the sources
    happen to be polled: a source that is running behind in arrival order
    simply causes the other queues to grow until it catches up, instead
    of causing its own messages to go unmatched.
    """
 
    def __init__(
        self,
        name: str,
        broker: Broker,
        cfg : dict
    ):
        super().__init__(name, broker)
 
        self.cfg = AproxTimeSyncConfig(cfg)
        self.topics = self.cfg.input_topics
        self.slop_ns = self.cfg.slop_ns
        self.max_queue_size = self.cfg.max_queue_size
 
        self.queues: list[deque] = [deque() for _ in self.topics]
        self.closed = False
 
        # Diagnostics tooling can ignore
        self.emitted = 0
        self.dropped = 0
        self.overflowed = 0
 
        self.pub = self.declare_publisher(self.cfg.output_topic)
 
        self.subs: list[Subscription] = [
            self.declare_subscription(
                topic,
                lambda msg, index=index: self.sample_callback(index, msg),
            )
            for index, topic in enumerate(self.topics)
        ]
 
    def sample_callback(self, index, msg):
        queue = self.queues[index]
        queue.append(msg)
 
        # Backstop only. Under normal operation queue depth is bounded by
        # the skew between sources, not by this. If it trips, a source has
        # stalled or died and we would otherwise grow without limit.
        if len(queue) > self.max_queue_size:
            queue.popleft()
            self.overflowed += 1
            if self.overflowed % 1000 == 1: pass
                # logger.warning(
                #     "%s: queue for %s exceeded %d; is that source still publishing?",
                #     self.name, self.topics[index], self.max_queue_size,
                # )
 
        self._drain()
 
    def close(self):
        """Signal end of input. Flushes whatever can still be matched.
 
        Without this the final few sets are held back, because the node
        cannot otherwise know that no closer partner is still coming.
        """
        self.closed = True
        self._drain()
 
    def _drain(self):
        while all(self.queues):
            heads = [queue[0] for queue in self.queues]
            stamps = [msg.timestamp_ns for msg in heads]
 
            oldest = min(stamps)
            newest = max(stamps)
            spread = newest - oldest
 
            index_oldest = stamps.index(oldest)
            queue_oldest = self.queues[index_oldest]
 
            # Could the *next* message on the laggard topic give a tighter
            # set than its current head? If so the head is not the best
            # match; discard it and reconsider.
            if len(queue_oldest) > 1:
                if abs(queue_oldest[1].timestamp_ns - newest) <= spread:
                    queue_oldest.popleft()
                    self.dropped += 1
                    continue
            elif not self.closed:
                # Only one candidate on that topic so far, so we cannot yet
                # prove it is the best one. Wait for more data.
                return
 
            if spread <= self.slop_ns:
                self.pub.publish(tuple(heads))
                for queue in self.queues:
                    queue.popleft()
                self.emitted += 1
            else:
                # The oldest head is unmatchable: every message still to
                # come on the other topics is newer still, so nothing will
                # ever be closer to it than what we already have.
                queue_oldest.popleft()
                self.dropped += 1
 
    @override
    def handle_message(self, message):...
    def stats(self) -> dict:
        return {
            "emitted": self.emitted,
            "dropped": self.dropped,
            "overflowed": self.overflowed,
            "queued": [len(queue) for queue in self.queues],
        }

class AproxTimeSyncConfig:
    def __init__(self, cfg : dict):
        self.input_topics : list[str] = cfg["input_topics"]
        self.output_topic : str = cfg["output_topic"]
        self.slop_ns : int = cfg.get("slop_ns", 20_000_000)
        self.max_queue_size : int = cfg.get("max_queue_size", 100_000)
