"""Utilities for constructing a Visualization pipeline DAG from a yaml config file.

"""
from collections import defaultdict
from registry import create_loader
from loaders.base import Loader
from loaders.timestamp import TimeParser, SecondAndNanoParser, ISOTimeParser
from sources.datasource import DataSource, CSVDataSource
from pathlib import Path
import yaml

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

    raise ValueError(f"{type} is not a valid time format")
    


def _parse_data_source(name, data_source):
    # load in timestamp parser
    time_parser = _create_timestamp_parser(data_source["time"]["type"])
    time_keys = data_source["time"]["keys"]
    source = data_source["source"]
    path = data_source["path"]

    ds = _create_datasource(name, source, path, time_parser, time_keys)

    outputs = data_source["outputs"]
    source_loaders : dict[str, Loader] = {}
    for out_name, out_data in outputs.items():
        source_loaders[out_name], outType = create_loader(out_data["loader"], f"{name}.{out_name}", out_data["format"])

    print(source_loaders)
    print(outType)
    return ds, source_loaders

    
def _resolve_dependencies(dict_sources):...
    # Here we are looking at the outputs from the requested sources
    # and veryifying compatibility with the viewer
def _parse_visualization(name, view, synch):...

def build_graph(yaml_filepath : Path, entity_root : str = "robot"):

    with open(yaml_filepath, 'r') as file:
        data = yaml.safe_load(file)
    data_sources = data.get("data_sources")
    for source_name, data in data_sources.items():
        entity_path = f"{entity_root}/{source_name}"
        print(entity_path)
        print(data)
        _parse_data_source(source_name, data)
    # Load data sources
    # Expose capabilities
    # Attempt to connect capabilities
