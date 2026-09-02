from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from .domain_objects import RawEntry, DataPoint

T = TypeVar("T")

class Loader(ABC, Generic[T]):
    """
    Converts RawEntry -> DataPoint[T]
    """

    def __init__(self, stream_name : str, format: list[str]):
        self.stream_name = stream_name
        self.format = format

    @abstractmethod
    def load(self, entry : RawEntry) -> DataPoint[T]:...
