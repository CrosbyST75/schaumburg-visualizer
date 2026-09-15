from typing import Optional
from loaders.domain_objects import DataPoint, SynchronizedData

# TODO fix stalling bug, if we declare an output to a multi-out source then it breaks
class _Subscription:
    def __init__(self, streams: list[str], callback):
        self.streams = streams
        self.callback = callback
        self.last_ts: Optional[int] = None
        # Index into each stream's buffer this subscriber has consumed up to.
        self.consumed: dict[str, int] = {s: 0 for s in streams}


class Synchronizer:
    def __init__(self):
        self.buffers: dict[str, list[DataPoint]] = {}
        self.subscribers: list[_Subscription] = []

    def subscribe(self, streams: list[str], callback):
        print(f"Subscribing w/ streams {streams}")
        self.subscribers.append(_Subscription(streams, callback))

    def add(self, stream: str, point: DataPoint):
        self.buffers.setdefault(stream, []).append(point)
        self._try_synchronize(stream)

    def _try_synchronize(self, changed_stream: str):
        for sub in self.subscribers:
            if changed_stream not in sub.streams:
                continue  # this subscriber doesn't depend on the stream that just changed

            if not all(self.buffers.get(s) for s in sub.streams):
                continue  # missing data for one of the dependencies

            timestamp = min(self.buffers[s][-1].timestamp_ns for s in sub.streams)
            if timestamp == sub.last_ts:
                continue  # nothing new to emit for this subscriber

            values = {}
            new_consumed = {}
            for s in sub.streams:
                result = self._interpolate_at(s, timestamp, sub.consumed[s])
                if result is None:
                    break
                value, idx = result
                values[s] = value
                new_consumed[s] = idx
            else:
                sub.callback(
                    SynchronizedData(timestamp_ns=timestamp, values=values)
                )
                sub.last_ts = timestamp
                sub.consumed.update(new_consumed)

        self._prune()

    def _interpolate_at(self, stream: str, timestamp_ns: int, start_idx: int):
        buffer = self.buffers[stream]
        before = None
        before_idx = start_idx
        after = None

        for i in range(start_idx, len(buffer)):

            point = buffer[i]
            if point.timestamp_ns <= timestamp_ns:
                before = point
                before_idx = i
            if point.timestamp_ns >= timestamp_ns:
                after = point
                break

        if before is None or after is None:
            return None
        if before.timestamp_ns == after.timestamp_ns:
            return before.value, before_idx
        alpha = (timestamp_ns - before.timestamp_ns) / (
            after.timestamp_ns - before.timestamp_ns
        )
        return before.value.interpolate(after.value, alpha), before_idx

    def _prune(self):
        for stream, buffer in self.buffers.items():
            consumers = [
                sub.consumed[stream] for sub in self.subscribers if stream in sub.streams
            ]
            if not consumers:
                continue
            low_water = min(consumers)
            if low_water > 0:
                del buffer[:low_water]
                for sub in self.subscribers:
                    if stream in sub.streams:
                        sub.consumed[stream] -= low_water
