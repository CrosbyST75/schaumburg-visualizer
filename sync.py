from typing import Any
from collections import deque, defaultdict
from loaders.domain_objects import DataPoint, SynchronizedData

class Synchronizer:

    def __init__(self):
        self.buffers: dict[str, list[DataPoint]] = {}
        self.subscribers = []

    def subscribe(
        self,
        streams: list[str],
        callback,
    ):
        self.subscribers.append(
            (streams, callback)
        )

    def add(
        self,
        stream: str,
        point: DataPoint,
    ):
        self.buffers.setdefault(stream, []).append(point)

        self._try_synchronize()

    def _try_synchronize(self):
        for streams, callback in self.subscribers:

            # Need data from every dependency.
            if not all(
                stream in self.buffers and self.buffers[stream]
                for stream in streams
            ):
                continue

            # For this simple test, synchronize to
            # the newest timestamp that we can support.
            timestamp = min(
                self.buffers[stream][-1].timestamp_ns
                for stream in streams
            )

            values = {}

            for stream in streams:
                value = self._interpolate_at(
                    stream,
                    timestamp,
                )

                if value is None:
                    break

                values[stream] = value
            else:
                callback(
                    SynchronizedData(
                        timestamp_ns=timestamp,
                        values=values,
                    )
                )

    def _interpolate_at(
        self,
        stream: str,
        timestamp_ns: int,
    ):
        buffer = self.buffers[stream]

        before = None
        after = None

        for point in buffer:
            if point.timestamp_ns <= timestamp_ns:
                before = point

            if point.timestamp_ns >= timestamp_ns:
                after = point
                break

        if before is None or after is None:
            return None

        if before.timestamp_ns == after.timestamp_ns:
            return before.value

        alpha = (
            timestamp_ns - before.timestamp_ns
        ) / (
            after.timestamp_ns - before.timestamp_ns
        )

        return before.value.interpolate(
            after.value,
            alpha,
        )
