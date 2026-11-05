from typing import Literal

from .node import Node

SOURCE_REGISTRY: dict[str, Node] = {}
LOADER_REGISTRY: dict[str, Node] = {}
PROCESSOR_REGISTRY: dict[str, Node] = {}
SINK_REGISTRY: dict[str, Node] = {}
REPORT_REGISTRY: dict[str, Node] = {}

_REGISTRIES = {
    "source": SOURCE_REGISTRY,
    "loader": LOADER_REGISTRY,
    "filter": PROCESSOR_REGISTRY,
    "visual": SINK_REGISTRY,
    "report": REPORT_REGISTRY,
}


def register_node(
    category: Literal["source", "loader", "filter", "visual", "report"], key: str
):
    def wrap(cls):
        _REGISTRIES[category][key] = cls
        return cls

    return wrap


def get_registry(section_name: str) -> dict[str, Node]:
    category = section_name.rstrip("s")
    if category not in _REGISTRIES:
        raise ValueError(
            f"Unkown config section {section_name!r}. Valid: {[k + 's' for k in _REGISTRIES]}"
        )
    return _REGISTRIES[category]
