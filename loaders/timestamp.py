from datetime import datetime
from typing import Any
from abc import ABC, abstractmethod
from .domain_objects import Timestamp

class TimeParser(ABC):
    """
    Converts source-specific timestamps into the internal representation.

    Internally, the entire pipeline should use nanoseconds since Unix epoch.
    """
    @abstractmethod
    def parse(self, value : Any) -> Timestamp:...

# class SecondAndNanosecond(TimeParser):
#     """Timestamp is already in nanoseconds."""

class ISOTimeParser(TimeParser):
    def parse(self, value : Any) -> Timestamp:
        if isinstance(value, datetime):
            dt = value
        else:
            dt = datetime.fromisoformat(str(value))

        return int(dt.timestamp() * 1_000_000_000)
