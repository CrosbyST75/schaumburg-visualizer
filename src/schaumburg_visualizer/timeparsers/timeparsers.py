from datetime import datetime
from typing import Any
from abc import ABC, abstractmethod
from ..messages.raw import Timestamp

class TimeParser(ABC):
    """
    Converts source-specific timestamps into the internal representation.

    Internally, the entire pipeline should use nanoseconds since Unix epoch.
    """
    @abstractmethod
    def parse(self, value : Any) -> Timestamp:...

class SecondAndNanoParser(TimeParser):
    def parse(self, value : Any) -> Timestamp:
        return int(value[0]) * 10**9 + int(value[1])

class NanoParser(TimeParser):
    def parse(self, value : Any) -> Timestamp:
        return int(value[0])

class ISOTimeParser(TimeParser):
    def parse(self, value : Any) -> Timestamp:
        iso_time = value[0]
        if isinstance(iso_time, datetime):
            dt = iso_time
        else:
            dt = datetime.fromisoformat(str(iso_time))

        return int(dt.timestamp() * 1_000_000_000)
