"""Utilities for constructing a Visualization pipeline DAG from a yaml config file.

"""
import asyncio
from sync import Synchronizer
from views.registry import visual, create_view, View
from typing import Any
from collections import defaultdict
from registry import create_loader
from loaders.base import Loader
from loaders.timestamp import TimeParser, SecondAndNanoParser, ISOTimeParser, NanosecondParser
from sources.datasource import DataSource, CSVDataSource
from pathlib import Path
import yaml


import rerun as rr
import rerun.blueprint as rrb
# Produces a DAG pipeline
# Tool to validate the DAG as well
# TODO replace with plugin commands
def _create_datasource(name : str, 
                       source : str, 
                       path : str,
                       time_parser : TimeParser,
                       time_keys : list[str]) -> DataSource:
    if source == "csv":
        return CSVDataSource(name, path, time_keys, time_parser)

    raise ValueError(f"{source} is not a valid source")

def _create_timestamp_parser(type : str) -> TimeParser:
    if type == "ns":
        return SecondAndNanoParser()
    elif type == "iso":
        return ISOTimeParser()
    elif type == "epoch_ns":
        return NanosecondParser()

    raise ValueError(f"{type} is not a valid time format")
    
def _parse_data_source(name, data_source):
    """Creates a data readers and a list of loader objects"""
    # load in timestamp parser
    time_parser = _create_timestamp_parser(data_source["time"]["type"])
    time_keys = data_source["time"]["keys"]
    source = data_source["source"]
    path = data_source["path"]

    ds = _create_datasource(name, source, path, time_parser, time_keys)

    outputs = data_source["outputs"]
    lookup_table : dict[str, tuple[Loader, Any]] = {}
    # String tied to the loader and ouput type
    loader_list : list[Loader] = []
    for out_name, out_data in outputs.items():
        data, outType = create_loader(out_data["loader"], f"{name}.{out_name}", out_data["format"])
        lookup_table[out_name] = (data, outType)
        loader_list.append(data)
        # print(source_loaders)
        # print(outType)
    return ds, loader_list, lookup_table


class DAG:
    def __init__(self, sync : Synchronizer):
        self.sync : Synchronizer = sync
        self.sources : list[tuple[DataSource, list[Loader]]] = []

    def add_datasource(self, ds : DataSource, loaders : list[Loader]):
        self.sources.append((ds, loaders))

    def add_view(self, streams : list[str], view : View):
        self.sync.subscribe(streams=streams, callback=view.update)

    async def run(self):
        consumers = []
        for (source, loaders) in self.sources:
            consumers.append(self._consume(source, self.sync, loaders))

        await asyncio.gather(*consumers)


    async def _consume(self, source, sync, loaders, limit=None):
        count = 0
        async for entry in source.entries():
            for loader in loaders:
                point = loader.load(entry)
                if point is not None:
                    sync.add(loader.stream_name, point)
            count += 1
            if limit is not None and count >= limit:
                break

# processor(dict, bindings)
# processor.add(dp) -> output for visualizer.
# source.create_publisher("topic", type, q)
# filter_class.create_subscription("topic", type, q)
# filter_class.create_publisher("topic", [type, type], q)
# source publishes a topic
# filter cb() 

def build_graph(yaml_filepath: Path, entity_root: str = "robot"):

    sync = Synchronizer()
    dag = DAG(sync)

    with open(yaml_filepath, 'r') as file:
        config = yaml.safe_load(file)          # renamed from `data`

    data_sources_yaml = config.get("data_sources")
    source_table = {}
    data_source_list = []
    for source_name, source_cfg in data_sources_yaml.items():   # renamed
        entity_path = f"{entity_root}/{source_name}"
        print(entity_path)
        # print(source_cfg)
        data_source, loader_list, lookup_table = _parse_data_source(source_name, source_cfg)
        data_source_list.append(data_source)
        source_table[source_name] = lookup_table
        print(lookup_table)

        dag.add_datasource(data_source, loader_list)

    visual_yaml = config.get("visualizations")    # now reads the real top-level dict

    # Naming convention needs to be ironed out for rendering to screen
    visuals = []
    for viz_name, viz_cfg in visual_yaml.items():  # renamed here too, same bug risk
        deps = viz_cfg["depends_on"]
        # How do I mark entity path
        view = create_view(f"{entity_root}/{viz_name}", viz_cfg["loader"], source_table, deps, viz_cfg["config"])
        dag.add_view(deps.values() ,view)
        visuals.append(view)

    
    views = [v.blueprint() for v in visuals]
    blueprint = rrb.Blueprint(rrb.Grid(*views))
    rr.send_blueprint(blueprint)
    asyncio.run(dag.run())
    # This has built out a compatible system.
    # graph construction should produce an item that can be used to start the process
    
    # Load data sources
    # Expose capabilities
    # Attempt to connect capabilities
