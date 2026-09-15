from loaders.domain_objects import SynchronizedData
from typing import Any, Protocol, runtime_checkable
import rerun.blueprint as rrb

@runtime_checkable
class View(Protocol):
    def __init__(self, entity_path : str, bindings : dict[str, str],  config : dict):...
    def update(self, data: SynchronizedData):...
    def blueprint(self) -> rrb.View:...

# List of input variables
_VISUAL_REGISTRY: dict[str, tuple[type[View], dict[str, type]]] = {}


def visual(name: str, schema: dict[str, type]):
    def wrap(cls):
        _VISUAL_REGISTRY[name] = (cls, schema)
        return cls
    return wrap

def create_view(entity_path, loader_name, data_source_table, dependency_wiring, config) -> View:
    if loader_name not in _VISUAL_REGISTRY:
        raise ValueError(f"The visual loader {loader_name} was not found in the registry.\n Here are the available loaders {_VISUAL_REGISTRY.keys()}.")

    cls, reqs = _VISUAL_REGISTRY[loader_name]

    for req_name, path_to_datasource in dependency_wiring.items():
        if req_name not in reqs:
            raise ValueError(f"Invalid dependency. {loader_name} is expecting the following keys for inputs {reqs}.")



        source, output = path_to_datasource.split(".")
        outType = data_source_table[source][output][1]

        
        if not issubclass(outType, reqs[req_name]):
            raise ValueError(f"Was expecting type {reqs[req_name]}, instead got type {outType}.")

    return cls(entity_path, dependency_wiring, config)
