from ros_exp.views import Spatial_View
from collections import deque
import asyncio
from ros_exp.datasource import CSVDataSource, DataSource
from pathlib import Path
from loaders.timestamp import TimeParser, NanosecondParser, SecondAndNanoParser
from ros_exp.node import Node, Broker, Subscription
from ros_exp.messages import Position, Orientation, RawEntry
import logging
import rerun as rr

logger = logging.getLogger(__name__)

class PositionLoader(Node):
    def __init__(self, name, broker, format):
        super().__init__(name, broker)
        self.format = format
        self.pub = self.declare_publisher(f"{self.name}")
        # Subscribes to DS and then Raw -> Position
    def callback(self, message : RawEntry) -> None:
        # print("Got callback")
        x, y, z = (float(message.fields[k]) for k in self.format)
        self.pub.publish(Position(x, y, z, message.timestamp_ns))

class OrientationLoader(Node):
    def __init__(self, name, broker, format):
        super().__init__(name, broker)
        self.format = format
        self.pub = self.declare_publisher(f"{self.name}")

    def callback(self, message : RawEntry):
        x, y, z, w = (float(message.fields[k]) for k in self.format)
        self.pub.publish(Orientation(x, y, z, w, message.timestamp_ns))

# Example Processing chain
class proc_pos1(Node):
    def __init__(self, name, broker):
        super().__init__(name, broker)
        self.pub = self.declare_publisher(f"{self.name}")

    def callback(self, message : Position):
        x = message.x * -1
        y = message.y * -1
        z = message.z * -1

        self.pub.publish(Position(x, y, z, message.timestamp_ns))


class ViewNode(Node):
    def __init__(self, name, broker, input_topic, view_fn):
        super().__init__(name, broker)
        self.view_fn = view_fn
        self.declare_subscription(input_topic, self.callback)
        self.frame_count = 0

    def callback(self, message):
        self.view_fn(*message)
        self.frame_count+=1

def example_view(pos: Position, ori: Orientation):
    # print(f"{pos}")
    pass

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
        topics: list[str],
        output_topic: str,
        slop_ns: int = 20_000_000,
        max_queue_size: int = 100_000,
    ):
        super().__init__(name, broker)
 
        self.topics = topics
        self.slop_ns = slop_ns
        self.max_queue_size = max_queue_size
 
        self.queues: list[deque] = [deque() for _ in topics]
        self.closed = False
 
        # Diagnostics -- cheap, and the only way to tell a sync problem
        # from a data problem after the fact.
        self.emitted = 0
        self.dropped = 0
        self.overflowed = 0
 
        self.pub = self.declare_publisher(output_topic)
 
        self.subs: list[Subscription] = [
            self.declare_subscription(
                topic,
                lambda msg, index=index: self.sample_callback(index, msg),
            )
            for index, topic in enumerate(topics)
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
            if self.overflowed % 1000 == 1:
                logger.warning(
                    "%s: queue for %s exceeded %d; is that source still publishing?",
                    self.name, self.topics[index], self.max_queue_size,
                )
 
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
 
    def stats(self) -> dict:
        return {
            "emitted": self.emitted,
            "dropped": self.dropped,
            "overflowed": self.overflowed,
            "queued": [len(queue) for queue in self.queues],
        }

async def run_sources(sources : list[DataSource]):
    await asyncio.gather(*(source.start() for source in sources))

if __name__ == "__main__":
    broker = Broker()
    rr.init("demo", spawn=True)
    rr.log("/", rr.ViewCoordinates.RIGHT_HAND_Z_UP, static=True)

    # Next step is making you more generic and prove that this system can handle async data well
    opti_csv = CSVDataSource(
        "/optitrack_csv/raw_entry",
        broker,
        Path("./data/OrinSync_Take 2026-08-05 03.34.38 PM.csv"),
        ["point_a_windows_time_ns"],
        NanosecondParser(),
    )
    
    imu_csv = CSVDataSource(
        "/imu_csv/raw_entry",
        broker,
        Path("./data/ism6hg256x_2026-08-05_15-34-38.csv"),
        ["timestamp_s", "timestamp_ns"],
        SecondAndNanoParser(),
    )

    # Both loaders subscribe to the CSV source's actual output topic.
    opti_pos = PositionLoader("/optitrack/position", broker, ["pos_x", "pos_y", "pos_z"])
    opti_ori = OrientationLoader("/optitrack/orientation", broker, ["rot_x", "rot_y", "rot_z", "rot_w"])

    opti_pos.declare_subscription("/optitrack_csv/raw_entry")
    opti_ori.declare_subscription("/optitrack_csv/raw_entry")

    imu_ori = OrientationLoader("/imu/orientation", broker, ["quat_x", "quat_y", "quat_z", "quat_w"])
    imu_ori.declare_subscription("/imu_csv/raw_entry")

    # Filter subscribes to the position loader's actual publish topic.
    position_filter = proc_pos1("/filter/position", broker)
    position_filter.declare_subscription("/optitrack/position")

    # Sync node declares its own subscriptions to filter + orientation, and its own output topic.
    sync_node = AproxTimeSync(
        "sync",
        broker,
        # topics=["/filter/position", "/optitrack_ori/orientation"],
        topics=["/optitrack/position", "/imu/orientation"],
        output_topic="/sync/synced",
    )

    sync_node_2 = AproxTimeSync(
        "sync",
        broker,
        # topics=["/filter/position", "/optitrack_ori/orientation"],
        topics=["/optitrack/position", "/optitrack/orientation"],
        output_topic="/sync/opti",
    )
    # View subscribes to the sync node's output.
    view = Spatial_View("/robot/pose", broker, "/sync/synced", None)
    view2 = Spatial_View("/robot/pose2", broker, "/sync/opti", None)
    print("====")

    # Sanity check before any data flows.
    warnings = broker.validate()
    for w in warnings:
        print(f"WARNING: {w}")
    print("====")
    # graph = broker.build_dependency_graph()
    # render_dependency_graph(graph)
    

    asyncio.run(run_sources([opti_csv, imu_csv]))
    sync_node.close()
    # print(view.frame_count, sync_node.stats())
    # Still need a way to read the config

