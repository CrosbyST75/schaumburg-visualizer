import asyncio
from pathlib import Path
from typing import Any

from ...core import Node, Broker
from ...messages.raw import RawEntry
from ...core.registry import register_node
from ...timeparsers.timefactory import create_timestamp_parser
from .base import DataSource

class CSVConfig:
    def __init__(self, cfg : dict):
        filename =  cfg["filepath"]
        time_parser_name = cfg["time"]["type"]

        self.time_keys : list[str] = cfg["time"]["keys"]
        self.time_parser = create_timestamp_parser(time_parser_name)
        self.filepath = Path(filename)



@register_node("source", "csv")
class CSVDataSource(Node, DataSource):
    """A source that implements the start function on a CSV file.

    A csv_filepath and how to parse time in the rows needs to be provided on creation and then then it publishes
    RawEntries like any other source.
    """
    def __init__(self, name : str, broker : Broker, cfg : dict):
        super().__init__(name, broker)
        self.cfg = CSVConfig(cfg)
        self.pub = self.declare_publisher(f"{self.entity_path}")

    async def start(self):
        import csv

        with open(self.cfg.filepath, "r", newline="") as f:
            print(f"Opening {self.entity_path}")
            reader = csv.DictReader(f)

            for _, row in enumerate(reader):
                timestamp_value = []

                for key in self.cfg.time_keys:
                    if key in row:
                        timestamp_value.append(row[key])

                timestamp = self.cfg.time_parser.parse(
                        timestamp_value
                        )

                self.pub.publish(RawEntry(self.entity_path, timestamp, dict(row)))
                await asyncio.sleep(0) # Do this to force the async func to cede time to the other sources.


    # This is kind of ugly for the sources we are making, might want to look at cleanier impl in the future
    def handle_message(self, message : Any):
        raise NotImplementedError("Source Nodes Should not have callbacks")


