import asyncio
from ros_exp.messages import RawEntry
from loaders.timestamp import TimeParser
from ros_exp.node import Node
from typing import Protocol

class DataSource(Protocol):
    async def start(self):...

class CSVDataSource(Node, DataSource):
    def __init__(self, name, broker, csv_filepath, time_keys : list[str], time_parser : TimeParser):
        super().__init__(name, broker)
        self.time_keys = time_keys
        self.time_parser = time_parser
        self.filepath = csv_filepath
        self.pub = self.declare_publisher(f"{self.name}")

    async def start(self):
        import csv

        with open(self.filepath, "r", newline="") as f:
            print("Opening file")
            reader = csv.DictReader(f)

            for _, row in enumerate(reader):
                timestamp_value = []

                for key in self.time_keys:
                    if key in row:
                        timestamp_value.append(row[key])

                timestamp = self.time_parser.parse(
                        timestamp_value
                        )

                self.pub.publish(RawEntry(self.name, timestamp, dict(row)))
                await asyncio.sleep(0)

