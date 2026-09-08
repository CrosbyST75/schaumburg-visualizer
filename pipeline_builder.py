"""Utilities for constructing a Visualization pipeline DAG from a yaml config file.

"""
from sync import Synchronizer
from views.registry import visual, create_view
from typing import Any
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
    

# We should also take not of the output
# This way we can compare the ouputs when resolving dependencies
def _parse_data_source(name, data_source):
    """Creates a data readers and a list of loader objects"""
    # load in timestamp parser
    time_parser = _create_timestamp_parser(data_source["time"]["type"])
    time_keys = data_source["time"]["keys"]
    source = data_source["source"]
    path = data_source["path"]

    ds = _create_datasource(name, source, path, time_parser, time_keys)

    outputs = data_source["outputs"]
    source_loaders : dict[str, tuple[Loader, Any]] = {}
    # String tied to the loader and ouput type
    for out_name, out_data in outputs.items():
        data, outType = create_loader(out_data["loader"], f"{name}.{out_name}", out_data["format"])
        source_loaders[out_name] = (data, outType)
        # print(source_loaders)
        # print(outType)
    return ds, source_loaders

    
# def _resolve_dependencies(dict_sources, type_reqs, bindings):
#     if len(bindings) != len(type_reqs):
#         raise ValueError("Incorrect number of dependencies")
#
#     for name, pointer_to_type in bindings.items():
#         if name not in type_reqs:
#             raise ValueError("The key does not exist for this view")
#
#         source, output = pointer_to_type.split(".")
#         outType = dict_sources[source][output][1]
#
#         if not issubclass(outType, type_reqs[name]):
#             print(outType)
#             print(type_reqs[name])
#             raise ValueError("Dependency does not produce the desired type")
#     print("All good!")

    # Given a dependcy table and our source table
    # Look up item in table and verify it exists
    # Then we want we look at its output and see if it validates one of the vis' loaders inputs

    # Here we are looking at the outputs from the requested sources
    # and veryifying compatibility with the viewer
def _parse_visualization(name, view, sync):...
    #Step one resolve dependencies
    # Verify they exist and resolve outputs outputs

def build_graph(yaml_filepath: Path, entity_root: str = "robot"):

    sync = Synchronizer()

    with open(yaml_filepath, 'r') as file:
        config = yaml.safe_load(file)          # renamed from `data`

    data_sources_yaml = config.get("data_sources")
    source_table = {}
    for source_name, source_cfg in data_sources_yaml.items():   # renamed
        entity_path = f"{entity_root}/{source_name}"
        print(entity_path)
        print(source_cfg)
        data_source, dic = _parse_data_source(source_name, source_cfg)
        source_table[source_name] = dic
        print(dic)

    visual_yaml = config.get("visualizations")    # now reads the real top-level dict
    for viz_name, viz_cfg in visual_yaml.items():  # renamed here too, same bug risk
        # print(_VISUAL_REGISTRY)
        # view, reqs = _VISUAL_REGISTRY[viz_cfg["loader"]]
        deps = viz_cfg["depends_on"]
        create_view("sample_path", viz_cfg["loader"], source_table, deps, None)


    # Load data sources
    # Expose capabilities
    # Attempt to connect capabilities
