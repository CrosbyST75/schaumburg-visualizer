import asyncio
from typing import AsyncIterator
from abc import ABC, abstractmethod
from loaders.domain_objects import RawEntry
from loaders.timestamp import TimeParser

class DataSource(ABC):
    def __init__(self, name : str):
        self.name = name

    @abstractmethod
    async def entries(self) -> AsyncIterator[RawEntry]:
        yield # pragma: no cover


class CSVDataSource(DataSource):
    def __init__(self, name : str, path : str, time_keys: list[str], time_parser: TimeParser):
        super().__init__(name)
        self.path = path
        self.time_keys = time_keys
        self.time_parser = time_parser

    async def entries(self) -> AsyncIterator[RawEntry]:
        """
        Read CSV rows and turn them into RawEntry objects.

        Implementation can use csv.DictReader, pandas, polars, etc.
        """
        import csv

        with open(self.path, "r", newline="") as f:
            reader = csv.DictReader(f)

            for sequence, row in enumerate(reader):
                timestamp_value = row[self.time_keys[0]]

                timestamp = self.time_parser.parse(
                    timestamp_value
                )

                yield RawEntry(
                    source=self.name,
                    timestamp=timestamp,
                    fields=dict(row),
                )

                # Give the event loop an opportunity to run other sources.
                await asyncio.sleep(0)

