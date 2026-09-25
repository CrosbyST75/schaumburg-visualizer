from pathlib import Path
import asyncio
from typing import Any
from .base import DataSource

from src.schaumburg_visualizer.core.node import Node
from src.schaumburg_visualizer.core.broker import Broker
from src.schaumburg_visualizer.messages.raw import RawEntry
from loaders.timestamp import TimeParser

class CSVDataSource(Node, DataSource):
    """A source that implements the start function on a CSV file.

    A csv_filepath and how to parse time in the rows needs to be provided on creation and then then it publishes
    RawEntries like any other source.
    """
    def __init__(self, name : str, broker : Broker, csv_filepath : Path, time_keys : list[str], time_parser : TimeParser):
        super().__init__(name, broker)
        self.time_keys = time_keys
        self.time_parser = time_parser
        self.filepath = csv_filepath
        self.pub = self.declare_publisher(f"{self.entity_path}")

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

                self.pub.publish(RawEntry(self.entity_path, timestamp, dict(row)))
                await asyncio.sleep(0) # Do this to force the async func to cede time to the other sources.


    # This is kind of ugly for the sources we are making, might want to look at cleanier impl in the future
    def handle_message(self, message : Any):
        raise NotImplementedError("Source Nodes Should not have callbacks")


